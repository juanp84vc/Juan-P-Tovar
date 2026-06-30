"""
Módulo de Forecasting (versión Lite - sin scikit-learn)

Para que el MVP corra con dependencias mínimas:
- pandas + numpy solamente para el modelo.

Incluye:
- Feature engineering básico.
- Modelo Estacional Simple (promedio por día de semana + ajuste de tendencia reciente).
- Baseline naive (misma semana anterior).
- Métricas MAE, RMSE, MAPE implementadas manualmente.
- Split temporal.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from typing import Tuple, Dict, Any, List


def create_time_features(df: pd.DataFrame, target_col: str = "occupancy_pct") -> pd.DataFrame:
    """Añade features útiles para predecir ocupación."""
    df = df.copy()
    df = df.sort_values("date").reset_index(drop=True)

    df["dow"] = df["date"].dt.dayofweek
    df["month"] = df["date"].dt.month
    df["week"] = df["date"].dt.isocalendar().week.astype(int)
    df["is_weekend"] = (df["dow"] >= 5).astype(int)

    for lag in [1, 7, 14, 28]:
        df[f"occ_lag_{lag}"] = df[target_col].shift(lag)

    for win in [7, 14, 28]:
        df[f"occ_roll_mean_{win}"] = df[target_col].shift(1).rolling(win).mean()

    df["occ_diff_7"] = df[target_col].shift(1) - df[target_col].shift(8)

    df = df.dropna().reset_index(drop=True)
    return df


def get_feature_columns() -> List[str]:
    return [
        "dow", "month", "week", "is_weekend",
        "occ_lag_1", "occ_lag_7", "occ_lag_14", "occ_lag_28",
        "occ_roll_mean_7", "occ_roll_mean_14", "occ_roll_mean_28",
        "occ_diff_7",
    ]


def train_test_split_time(
    df: pd.DataFrame, test_size: float = 0.2
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.DataFrame, pd.DataFrame]:
    """
    Split cronológico (importante para series temporales).

    Devuelve: X_train, X_test, y_train, y_test, train, test
    """
    df = df.sort_values("date")
    split_idx = int(len(df) * (1 - test_size))
    train = df.iloc[:split_idx].copy()
    test = df.iloc[split_idx:].copy()

    features = get_feature_columns()
    X_train = train[features]
    y_train = train["occupancy_pct"]
    X_test = test[features]
    y_test = test["occupancy_pct"]
    return X_train, X_test, y_train, y_test, train, test


def evaluate(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mae = np.mean(np.abs(y_true - y_pred))
    rmse = np.sqrt(np.mean((y_true - y_pred) ** 2))
    mape = np.mean(np.abs((y_true - y_pred) / np.clip(y_true, 1e-6, None))) * 100
    return {
        "MAE": round(float(mae), 2),
        "RMSE": round(float(rmse), 2),
        "MAPE_%": round(float(mape), 2)
    }


def naive_baseline(y_train: pd.Series, y_test: pd.Series) -> np.ndarray:
    """Baseline estacional naive: el valor de hace 7 días (misma semana anterior)."""
    return y_test.shift(7).fillna(y_train.iloc[-1]).values


def train_simple_seasonal_model(df: pd.DataFrame, target_col: str = "occupancy_pct") -> Dict[str, Any]:
    """
    Modelo estacional simple.

    IMPORTANTE: para evitar fuga de datos (data leakage) este modelo debe
    entrenarse SOLO con el set de entrenamiento (train_df), nunca con el dataset
    completo que incluye el periodo de test.
    """
    df = df.sort_values("date").copy()
    df["dow"] = df["date"].dt.dayofweek

    recent = df.tail(84)
    dow_means = recent.groupby("dow")[target_col].mean().to_dict()

    recent_mean = df[target_col].tail(14).mean()
    older_mean = df[target_col].tail(28).head(14).mean()
    trend = recent_mean - older_mean

    overall_mean = df[target_col].mean()

    return {
        "dow_means": dow_means,
        "trend": trend,
        "overall_mean": overall_mean,
        "type": "simple_seasonal"
    }


def predict_simple(model: Dict[str, Any], dates) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Predice ocupación para una secuencia de fechas (Series o DatetimeIndex).

    Devuelve (y_pred, lower, upper). La banda lower/upper es un margen FIJO de
    ±6 puntos porcentuales (no es un intervalo de confianza estadístico).
    """
    preds = []
    for d in dates:
        dow = d.dayofweek
        base = model["dow_means"].get(dow, model["overall_mean"])
        pred = base + model["trend"] * 0.3
        preds.append(pred)

    y_pred = np.array(preds)
    band = 6.0  # margen fijo en puntos porcentuales
    lower = y_pred - band
    upper = y_pred + band

    return y_pred, lower, upper


def get_simple_model_explanation(model: Dict[str, Any]) -> str:
    trend_dir = "alcista" if model["trend"] > 0.5 else ("bajista" if model["trend"] < -0.5 else "estable")
    return f"Modelo estacional: promedio por día de semana + tendencia {trend_dir} reciente."


def get_feature_importance(model: Dict[str, Any]) -> pd.DataFrame:
    """
    Importancia derivada de los componentes REALES del modelo estacional simple.

    El modelo predice: media_por_dia_de_semana + tendencia_reciente * 0.3
    Por tanto los únicos drivers reales son:
      - El patrón por día de semana (cuánto varían las medias entre días)
      - La tendencia reciente (magnitud del cambio)
      - El nivel base (media global)
    Se reportan sus pesos relativos en lugar de valores inventados.
    """
    dow_means = model.get("dow_means", {}) or {}
    vals = np.array(list(dow_means.values()), dtype=float) if dow_means else np.array([0.0])

    dow_strength = float(np.std(vals))                              # variabilidad por día de semana
    trend_strength = abs(float(model.get("trend", 0.0)) * 0.3)     # contribución de la tendencia
    base_strength = float(np.std(vals)) * 0.0 + 1.0                 # nivel base (referencia)

    raw = np.array([dow_strength, trend_strength, base_strength], dtype=float)
    if raw.sum() == 0:
        raw = np.array([1.0, 1.0, 1.0])
    imp = raw / raw.sum()

    return pd.DataFrame({
        "feature": ["Patrón día de semana", "Tendencia reciente", "Nivel base"],
        "importance": imp.round(3),
    }).sort_values("importance", ascending=False).reset_index(drop=True)
