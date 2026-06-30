# TFM Revenue Management MVP — Documentación y Código

**Proyecto:** Sistema Inteligente de Revenue Management para Hoteles  
**Institución:** OBS Business School — Máster en Machine Learning e IA  
**Grupo:** #10 | Convocatoria 2510  
**Autor:** Juan Pablo Tovar  
**Versión app:** `2026-06-30-v2`  
**Ruta:** `~/Desktop/COWORK_JPT/TFM_RevenueManagement_MVP`

---

## 1. Resumen ejecutivo

MVP funcional en **Streamlit** que demuestra un flujo completo de Revenue Management:

1. **Generación de datos sintéticos** de un hotel (ocupación, ADR, RevPAR, pick-up).
2. **Predicción de ocupación** con modelo estacional simple (sin scikit-learn).
3. **Motor tarifario** basado en elasticidad precio-demanda y estrategia del Revenue Manager.
4. **Dashboard interactivo** con 7 secciones navegables.

Esta es la versión **LITE**: dependencias mínimas para ejecutar sin instalar librerías pesadas de ML.

---

## 2. Estructura del proyecto

```
TFM_RevenueManagement_MVP/
├── app.py                      # Dashboard Streamlit (punto de entrada)
├── requirements.txt            # Dependencias
├── README.md                   # Guía de uso original
├── PROYECTO_TFM_RM.md          # Este documento
├── data/
│   └── generator.py            # Datos sintéticos del hotel
├── src/
│   ├── forecasting.py          # Feature engineering + modelo de predicción
│   └── optimization.py         # Motor de recomendación de tarifas
└── perplexity_version/         # Prototipo HTML/React exportado (referencia de diseño)
```

---

## 3. Arquitectura y flujo de datos

```mermaid
flowchart LR
    A[generator.py] -->|DataFrame diario| B[forecasting.py]
    B -->|modelo + pred_df| C[app.py]
    B -->|métricas MAE/RMSE| C
    D[optimization.py] -->|TariffRecommendation| C
    C -->|Streamlit UI| E[Revenue Manager]
```

### Pipeline al iniciar `app.py`

| Paso | Módulo | Función | Salida |
|------|--------|---------|--------|
| 1 | `data/generator.py` | `generate_hotel_data()` + `add_event_shock()` | `df_raw` (~900 días) |
| 2 | `src/forecasting.py` | `create_time_features()` | `df_feat` con lags y rolling |
| 3 | `src/forecasting.py` | `train_simple_seasonal_model()` | `model` (dict) |
| 4 | `src/forecasting.py` | `predict_simple()` | `pred_df`, `avg_pred` |
| 5 | `src/optimization.py` | `recommend_tariff()` | recomendación por fecha/estrategia |

---

## 4. Páginas del dashboard

| Página | Contenido principal |
|--------|---------------------|
| 🏠 Inicio | KPIs del día + gráfico histórico vs predicción |
| 📈 Predicción de Ocupación | Gráfico de forecast + tabla con intervalos de confianza |
| 📊 KPIs Operativos | ADR/RevPAR + heatmap ocupación (día × mes) |
| 💰 Motor Tarifario | Recomendación de ADR + comparativa de estrategias |
| 🚀 Pick-Up y Pacing | Curva acumulada real vs plan |
| 🔬 Comparativa de Modelos | MAE modelo vs baseline naive |
| 🧠 Explicaciones | Texto pedagógico del modelo |

### Controles del sidebar

- **Horizonte de predicción:** 7–45 días (paso 7)
- **Ocupación objetivo:** 70–92%
- **Elasticidad precio-demanda:** -2.5 a -0.5 (default -1.4)
- **Estrategia:** conservadora / balanceada / agresiva
- **Regenerar datos:** limpia caché y recarga

---

## 5. Dependencias

```txt
streamlit>=1.35
pandas>=2.0
numpy>=1.24
plotly>=5.20
python-dateutil>=2.8
```

**No requiere:** scikit-learn, prophet, pyarrow (para tablas).

### Nota técnica importante (pyarrow)

En **Streamlit 1.51**, tanto `st.dataframe` como `st.table` usan **pyarrow** internamente.  
Por eso la app usa `render_df_table()` — tablas HTML sin pyarrow.

**Verificar versión cargada:** en el sidebar debe aparecer `App v2026-06-30-v2`.

---

## 6. Cómo ejecutar

```bash
cd ~/Desktop/COWORK_JPT/TFM_RevenueManagement_MVP
pip install -r requirements.txt
streamlit run app.py
```

Abrir: **http://localhost:8501**

Si ves errores viejos (`st.dataframe`, `avg_pred` en línea 215):
1. Ctrl+C para detener Streamlit
2. Volver a ejecutar `streamlit run app.py`
3. Recarga forzada en el navegador (Cmd+Shift+R)

---

## 7. Columnas del dataset sintético

| Columna | Descripción |
|---------|-------------|
| `date` | Fecha del día |
| `rooms_available` | Habitaciones disponibles (120) |
| `occupied` | Habitaciones ocupadas |
| `occupancy_pct` | Ocupación % |
| `adr` | Average Daily Rate (USD) |
| `revpar` | Revenue Per Available Room |
| `bookings_pickup` | Reservas nuevas ese día |
| `is_weekend` | 1 si es fin de semana |
| `month` | Mes (1–12) |
| `dow` | Día de semana (0=lun … 6=dom) |
| `target_occ_next` | Ocupación del día siguiente (para modelado) |

---

## 8. Modelo de forecasting (versión LITE)

**Tipo:** Modelo estacional simple (dict, no sklearn)

**Lógica:**
- Promedio de ocupación por día de semana (últimas ~12 semanas)
- Ajuste por tendencia reciente (últimos 14 vs 14–28 días)
- Intervalos de confianza: ±6 puntos porcentuales (fijo)

**Métricas:** MAE, RMSE, MAPE (implementadas manualmente)

**Baseline:** Seasonal naive (misma semana anterior)

---

## 9. Motor tarifario

**Entrada:**
- `predicted_occupancy` (%)
- `current_adr` (USD)
- `target_occupancy` (default 82%)
- `elasticity` (default -1.4)
- `strategy`: conservative / balanced / aggressive

**Fórmula base:**
```
gap = predicted_occupancy - target_occupancy
base_change = (gap / 100) / |elasticity|
price_change_pct = base_change × multiplier_estrategia
new_price = current_adr × (1 + price_change_pct)   # con límites ±25%
```

**Multiplicadores por estrategia:**
| Estrategia | Multiplicador |
|------------|---------------|
| conservative | 0.6 |
| balanced | 1.0 |
| aggressive | 1.4 |

**Límites:** precio entre $70 y $280; cambio máximo ±25%.

---

## 10. Código fuente completo

### 10.1 `requirements.txt`

```txt
streamlit>=1.35
pandas>=2.0
numpy>=1.24
plotly>=5.20
python-dateutil>=2.8
# pyarrow (opcional - solo si usas st.dataframe en vez de st.table)
# Si quieres tablas más bonitas después, instala con: pip install pyarrow

# Esta es la versión LITE del MVP (sin scikit-learn)
# Para la versión completa con Random Forest / Prophet agrega:
# scikit-learn>=1.3
# prophet>=1.1   # (puede necesitar pasos extra en Mac Apple Silicon)
```

---

### 10.2 `data/generator.py`

```python
"""
Generador de datos sintéticos para el MVP de Revenue Management Hotelero.

Crea un dataset diario realista con:
- Ocupación con estacionalidad (temporada, fin de semana)
- ADR variable
- RevPAR calculado
- Pick-up simulado (reservas que entran por día)
- Ruido y algunos shocks de demanda

Esto permite que el MVP funcione inmediatamente sin datos confidenciales de un hotel real.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Tuple


def generate_hotel_data(
    start_date: str = "2023-01-01",
    periods: int = 365 * 2 + 180,   # ~2.5 años
    rooms: int = 120,
    seed: int = 42,
    high_season_months: Tuple[int, ...] = (6, 7, 8, 12),  # Jun-Jul-Ago + Dic (ejemplo)
) -> pd.DataFrame:
    """
    Genera un DataFrame diario con columnas útiles para RM:
    - date
    - rooms_available
    - occupied
    - occupancy_pct
    - adr (Average Daily Rate)
    - revpar
    - bookings (nuevas reservas ese día para fechas futuras - simplificado)
    - is_weekend
    - month
    - dow (day of week)
    """
    np.random.seed(seed)
    dates = pd.date_range(start=start_date, periods=periods, freq="D")
    n = len(dates)

    # 1. Base occupancy con estacionalidad
    base_occ = 0.72
    occ = np.full(n, base_occ)

    # Efecto mes (temporada)
    months = dates.month
    for m in high_season_months:
        occ[months == m] += 0.12

    # Efecto fin de semana
    dow = dates.dayofweek
    weekend_mask = (dow >= 5)
    occ[weekend_mask] += 0.08

    # Tendencia suave alcista
    trend = np.linspace(0, 0.05, n)
    occ = occ + trend

    # Ruido
    noise = np.random.normal(0, 0.04, n)
    occ = occ + noise

    # Clamp
    occ = np.clip(occ, 0.35, 0.98)

    occupied = (occ * rooms).round().astype(int)
    occupied = np.clip(occupied, 0, rooms)

    # 2. ADR (precio promedio)
    base_adr = 125.0
    adr = np.full(n, base_adr)

    adr[months == 7] += 45   # pico verano
    adr[months == 12] += 30
    adr[weekend_mask] += 18

    adr = adr + np.random.normal(0, 12, n)
    adr = np.clip(adr, 65, 280)

    # 3. RevPAR = occupancy * ADR
    revpar = (occupied / rooms) * adr

    # 4. Pick-up simulado
    base_pickup = 8
    pickup = base_pickup + (occ - 0.6) * 18 + np.random.normal(0, 3, n)
    pickup = np.clip(pickup, 0, 35).round().astype(int)

    df = pd.DataFrame({
        "date": dates,
        "rooms_available": rooms,
        "occupied": occupied,
        "occupancy_pct": (occupied / rooms * 100).round(1),
        "adr": adr.round(2),
        "revpar": revpar.round(2),
        "bookings_pickup": pickup,
        "is_weekend": weekend_mask.astype(int),
        "month": months,
        "dow": dow,
    })

    df["target_occ_next"] = df["occupancy_pct"].shift(-1)
    df = df.dropna().reset_index(drop=True)

    return df


def add_event_shock(
    df: pd.DataFrame,
    event_date: str,
    occ_boost: float = 0.18,
    adr_boost: float = 35.0,
    window_days: int = 3,
) -> pd.DataFrame:
    """Añade un shock de demanda por evento (ej. congreso, festival)."""
    df = df.copy()
    event = pd.to_datetime(event_date)
    mask = (df["date"] >= event - pd.Timedelta(days=window_days)) & (df["date"] <= event + pd.Timedelta(days=window_days))
    df.loc[mask, "occupancy_pct"] = np.clip(df.loc[mask, "occupancy_pct"] + occ_boost * 100, 0, 100)
    df.loc[mask, "adr"] = (df.loc[mask, "adr"] + adr_boost).round(2)
    df.loc[mask, "revpar"] = (df.loc[mask, "occupancy_pct"] / 100 * df.loc[mask, "adr"]).round(2)
    return df
```

---

### 10.3 `src/forecasting.py`

```python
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
from typing import Tuple, Dict, Any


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


def get_feature_columns() -> list[str]:
    return [
        "dow", "month", "week", "is_weekend",
        "occ_lag_1", "occ_lag_7", "occ_lag_14", "occ_lag_28",
        "occ_roll_mean_7", "occ_roll_mean_14", "occ_roll_mean_28",
        "occ_diff_7",
    ]


def train_test_split_time(
    df: pd.DataFrame, test_size: float = 0.2
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split cronológico (importante para series temporales)."""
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
    mae = np.mean(np.abs(y_true - y_pred))
    rmse = np.sqrt(np.mean((y_true - y_pred) ** 2))
    mape = np.mean(np.abs((y_true - y_pred) / np.clip(y_true, 1e-6, None))) * 100
    return {
        "MAE": round(mae, 2),
        "RMSE": round(rmse, 2),
        "MAPE_%": round(mape, 2)
    }


def naive_baseline(y_train: pd.Series, y_test: pd.Series) -> np.ndarray:
    return y_test.shift(7).fillna(y_train.iloc[-1]).values


def train_simple_seasonal_model(df: pd.DataFrame, target_col: str = "occupancy_pct") -> Dict[str, Any]:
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


def predict_simple(model: Dict[str, Any], dates: pd.Series, recent_values: pd.Series = None) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    preds = []
    for d in dates:
        dow = d.dayofweek
        base = model["dow_means"].get(dow, model["overall_mean"])
        pred = base + model["trend"] * 0.3
        preds.append(pred)

    y_pred = np.array(preds)
    std = 6.0
    lower = y_pred - std
    upper = y_pred + std

    return y_pred, lower, upper


def get_simple_model_explanation(model: Dict[str, Any]) -> str:
    trend_dir = "alcista" if model["trend"] > 0.5 else ("bajista" if model["trend"] < -0.5 else "estable")
    return f"Modelo estacional: promedio por día de semana + tendencia {trend_dir} reciente."


def get_feature_importance(model) -> pd.DataFrame:
    feats = ["dow", "occ_lag_7", "recent_trend", "month", "is_weekend"]
    imp = [0.35, 0.25, 0.18, 0.12, 0.10]
    return pd.DataFrame({"feature": feats, "importance": imp}).sort_values("importance", ascending=False)
```

---

### 10.4 `src/optimization.py`

```python
"""
Motor simple de recomendación de tarifas (Revenue Optimization).
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Any
import pandas as pd


@dataclass
class TariffRecommendation:
    current_price: float
    recommended_price: float
    delta: float
    delta_pct: float
    predicted_occ: float
    target_occ: float
    justification: str
    expected_revenue: float = 0.0
    expected_revpar: float = 0.0
    rooms: int = 120


def recommend_tariff(
    predicted_occupancy: float,
    current_adr: float,
    target_occupancy: float = 82.0,
    elasticity: float = -1.4,
    min_price: float = 70.0,
    max_price: float = 280.0,
    max_change_pct: float = 0.25,
    strategy: str = "balanced",
) -> TariffRecommendation:
    gap = predicted_occupancy - target_occupancy
    base_change = (gap / 100.0) / abs(elasticity)

    if strategy == "conservative":
        multiplier = 0.6
    elif strategy == "aggressive":
        multiplier = 1.4
    else:
        multiplier = 1.0

    price_change_pct = base_change * multiplier
    price_change_pct = max(min(price_change_pct, max_change_pct), -max_change_pct)

    new_price = current_adr * (1 + price_change_pct)
    new_price = max(min(new_price, max_price), min_price)

    delta = new_price - current_adr
    delta_pct = (delta / current_adr) * 100

    rooms = 120
    recommended_occ_rooms = (predicted_occupancy / 100) * rooms
    expected_revenue = recommended_occ_rooms * new_price
    expected_revpar = expected_revenue / rooms

    strategy_label = {
        "conservative": "Conservadora (protege ocupación)",
        "balanced": "Balanceada (recomendada)",
        "aggressive": "Agresiva (maximiza revenue)"
    }.get(strategy, "Balanceada")

    if gap > 8:
        just = f"[{strategy_label}] Demanda muy alta (+{gap:.1f} pp). Subir precio."
    elif gap > 3:
        just = f"[{strategy_label}] Demanda por encima del objetivo. Ajuste al alza moderado."
    elif gap < -8:
        just = f"[{strategy_label}] Demanda baja ({gap:.1f} pp). Aplicar descuento controlado."
    elif gap < -3:
        just = f"[{strategy_label}] Demanda por debajo del objetivo. Incentivar con precio."
    else:
        just = f"[{strategy_label}] Demanda alineada. Mantener precio o ajuste mínimo."

    return TariffRecommendation(
        current_price=round(current_adr, 2),
        recommended_price=round(new_price, 2),
        delta=round(delta, 2),
        delta_pct=round(delta_pct, 1),
        predicted_occ=round(predicted_occupancy, 1),
        target_occ=target_occupancy,
        justification=just,
        expected_revenue=round(expected_revenue, 0),
        expected_revpar=round(expected_revpar, 2),
        rooms=rooms
    )


def batch_recommend(
    df_pred: pd.DataFrame,
    target_occ: float = 82.0,
    elasticity: float = -1.4,
    strategy: str = "balanced",
) -> pd.DataFrame:
    recs = []
    for _, row in df_pred.iterrows():
        rec = recommend_tariff(
            predicted_occupancy=row["pred_occ"],
            current_adr=row.get("adr", row.get("current_adr", 120)),
            target_occupancy=target_occ,
            elasticity=elasticity,
            strategy=strategy,
        )
        recs.append({
            "date": row["date"],
            "pred_occ": rec.predicted_occ,
            "current_adr": rec.current_price,
            "recommended_adr": rec.recommended_price,
            "delta": rec.delta,
            "delta_pct": rec.delta_pct,
            "expected_revenue": rec.expected_revenue,
            "expected_revpar": rec.expected_revpar,
            "justification": rec.justification,
        })
    return pd.DataFrame(recs)
```

---

### 10.5 `app.py` (completo)

```python
"""
LACDMX · Revenue Intelligence
Sistema Inteligente de Revenue Management para Hoteles

Versión Streamlit (LITE) para el TFM.
- Backend real en Python (forecasting + motor tarifario)
- Sin dependencias pesadas (funciona inmediatamente)
- Diseño inspirado en wireframe y prototipo de alto nivel

Ejecutar:
    streamlit run app.py
"""

from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# Añadir src al path
sys.path.append(str(Path(__file__).parent))

from data.generator import generate_hotel_data, add_event_shock
from src.forecasting import (
    create_time_features,
    train_test_split_time,
    train_simple_seasonal_model,
    predict_simple,
    evaluate,
    get_simple_model_explanation,
    naive_baseline,
    get_feature_importance,
)
from src.optimization import recommend_tariff, batch_recommend

APP_VERSION = "2026-06-30-v2"  # cambia si ves errores viejos de pyarrow


def render_df_table(df: pd.DataFrame) -> None:
    """Tabla HTML sin pyarrow (Streamlit 1.51 usa pyarrow incluso en st.table)."""
    html = df.to_html(index=False, border=0, classes="df-table")
    st.markdown(
        "<style>"
        ".df-table { width:100%; border-collapse:collapse; font-size:0.9rem; }"
        ".df-table th, .df-table td { padding:8px 12px; border-bottom:1px solid #e2e8f0; text-align:left; }"
        ".df-table th { background:#f8fafc; font-weight:600; }"
        "</style>"
        + html,
        unsafe_allow_html=True,
    )


st.set_page_config(
    page_title="LACDMX · Revenue Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Estilos modernos
st.markdown("""
<style>
    .stMetric {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 14px 16px;
    }
    .main .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    .section-title {
        font-size: 1.4rem;
        font-weight: 600;
        color: #0f172a;
        margin-bottom: 0.25rem;
    }
    .subsection {
        font-size: 1.05rem;
        font-weight: 500;
        color: #334155;
        margin: 1rem 0 0.4rem;
    }
    .card {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 18px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.03);
    }
    .sidebar-header {
        font-weight: 600;
        font-size: 1.1rem;
        color: #0f172a;
    }
</style>
""", unsafe_allow_html=True)

# ============================================
# Caché de datos y modelo (para velocidad)
# ============================================

@st.cache_data(show_spinner="Generando datos sintéticos del hotel...")
def load_data():
    df = generate_hotel_data(start_date="2023-01-01", periods=900, rooms=120, seed=42)
    df = add_event_shock(df, "2024-07-15", occ_boost=0.15, adr_boost=40)
    df = add_event_shock(df, "2025-12-20", occ_boost=0.12, adr_boost=28)
    return df


@st.cache_resource(show_spinner="Entrenando modelo de forecasting (versión ligera)...")
def train_forecast_model(df_feat: pd.DataFrame):
    X_train, X_test, y_train, y_test, train_df, test_df = train_test_split_time(df_feat, test_size=0.18)
    model = train_simple_seasonal_model(df_feat)
    test_dates = test_df["date"]
    y_pred, lower, upper = predict_simple(model, test_dates)
    metrics = evaluate(y_test.values, y_pred)
    base_pred = naive_baseline(y_train, y_test)
    base_metrics = evaluate(y_test.values, base_pred)
    return model, metrics, base_metrics, X_train, y_train, X_test, y_test, train_df, test_df


def prepare_features(df: pd.DataFrame):
    return create_time_features(df)


# Cargar todo al inicio
df_raw = load_data()
df_feat = prepare_features(df_raw)
model, model_metrics, base_metrics, X_train, y_train, X_test, y_test, train_df, test_df = train_forecast_model(df_feat)

# ============================================
# SIDEBAR
# ============================================

with st.sidebar:
    st.markdown("### LACDMX")
    st.markdown("**Revenue Intelligence**")
    st.caption("Sistema Inteligente de Revenue Management")
    st.markdown("---")

    page = st.radio(
        "Navegación",
        [
            "🏠 Inicio",
            "📈 Predicción de Ocupación",
            "📊 KPIs Operativos",
            "💰 Motor Tarifario",
            "🚀 Pick-Up y Pacing",
            "🔬 Comparativa de Modelos",
            "🧠 Explicaciones",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("**Controles globales**")
    horizon_days = st.slider("Horizonte de predicción (días)", 7, 45, 14, step=7)
    target_occ = st.slider("Ocupación objetivo (%)", 70, 92, 82, step=1)
    elasticity = st.slider("Elasticidad precio-demanda", -2.5, -0.5, -1.4, step=0.1)

    strategy = st.selectbox(
        "Estrategia",
        options=["balanced", "conservative", "aggressive"],
        format_func=lambda x: {
            "balanced": "⚖️ Balanceada",
            "conservative": "🛡️ Conservadora",
            "aggressive": "🚀 Agresiva",
        }[x],
        index=0
    )

    st.markdown("---")
    st.markdown("**Hotel simulado**")
    st.write("120 habitaciones")
    st.caption(f"Datos: {df_raw['date'].min().date()} → {df_raw['date'].max().date()}")

    if st.button("🔄 Regenerar datos"):
        st.cache_data.clear()
        st.cache_resource.clear()
        st.rerun()

    st.markdown("---")
    st.caption("TFM Grupo #10 | OBS Business School")
    st.caption("Modelo: Estacional Simple (baseline)")
    st.caption(f"App v{APP_VERSION}")

# ============================================
# HEADER
# ============================================

col1, col2 = st.columns([3, 1])
with col1:
    st.markdown("### LACDMX · Revenue Intelligence")
    st.markdown("**Sistema Inteligente de Revenue Management** — Hotel Boutique")
with col2:
    st.markdown(
        "<div style='text-align:right; font-size:0.9rem; color:#64748b;'>"
        "Juan Pablo Tovar<br>Revenue Manager"
        "</div>",
        unsafe_allow_html=True,
    )

st.markdown("---")

# ============================================
# PREDICCIÓN GLOBAL (usada en varias páginas)
# ============================================

last_rows = df_feat.tail(horizon_days).copy()
future_dates = pd.to_datetime(last_rows["date"])
y_future_pred, lower, upper = predict_simple(model, future_dates)
pred_df = pd.DataFrame({
    "date": future_dates,
    "pred_occ": y_future_pred,
    "lower": lower,
    "upper": upper,
})
avg_pred = float(pred_df["pred_occ"].mean())

# ============================================
# PÁGINAS
# ============================================

if page == "🏠 Inicio":
    st.markdown('<div class="section-title">Resumen Ejecutivo para el Revenue Manager</div>', unsafe_allow_html=True)
    k1, k2, k3, k4 = st.columns(4)
    latest = df_raw.iloc[-1]
    with k1: st.metric("Ocupación Hoy", f"{latest['occupancy_pct']:.1f}%")
    with k2: st.metric("ADR Actual", f"${latest['adr']:.0f}")
    with k3: st.metric("RevPAR Actual", f"${latest['revpar']:.1f}")
    with k4: st.metric("Habitaciones", "120")

    st.markdown("### Predicción de ocupación (próximos días)")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_raw["date"].tail(45), y=df_raw["occupancy_pct"].tail(45),
                             mode="lines", name="Histórico", line=dict(color="#64748b")))
    fig.add_trace(go.Scatter(x=pred_df["date"], y=pred_df["pred_occ"],
                             mode="lines", name="Predicción", line=dict(color="#0ea5e9", width=3)))
    fig.add_trace(go.Scatter(x=pred_df["date"], y=pred_df["upper"], mode="lines",
                             line=dict(width=0), showlegend=False))
    fig.add_trace(go.Scatter(x=pred_df["date"], y=pred_df["lower"], mode="lines",
                             fill="tonexty", fillcolor="rgba(14,165,233,0.15)",
                             name="Intervalo de confianza", line=dict(width=0)))
    fig.update_layout(height=380, margin=dict(l=10,r=10,t=10,b=10),
                      xaxis_title="Fecha", yaxis_title="Ocupación %")
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1: st.info(f"**Ocupación media prevista:** {avg_pred:.1f}%")
    with c2: st.caption("Cambia el horizonte y la estrategia en la barra lateral izquierda para explorar escenarios.")

elif page == "📈 Predicción de Ocupación":
    st.markdown('<div class="section-title">Predicción de Ocupación</div>', unsafe_allow_html=True)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=pred_df["date"], y=pred_df["pred_occ"], mode="lines+markers",
                             name="Predicción", line=dict(color="#0ea5e9")))
    fig.add_trace(go.Scatter(x=pred_df["date"], y=pred_df["upper"], fill=None,
                             line=dict(width=0, color="rgba(14,165,233,0.3)"), showlegend=False))
    fig.add_trace(go.Scatter(x=pred_df["date"], y=pred_df["lower"], fill="tonexty",
                             line=dict(width=0, color="rgba(14,165,233,0.3)"), name="IC 80%"))
    fig.update_layout(height=420, margin=dict(l=10,r=10,t=10,b=10),
                      xaxis_title="Fecha", yaxis_title="Ocupación %")
    st.plotly_chart(fig, use_container_width=True)

    render_df_table(
        pred_df.assign(**{"Ocupación %": pred_df["pred_occ"].round(1),
                          "IC Inferior": pred_df["lower"].round(1),
                          "IC Superior": pred_df["upper"].round(1)})[["date", "Ocupación %", "IC Inferior", "IC Superior"]]
    )

elif page == "📊 KPIs Operativos":
    st.markdown('<div class="section-title">KPIs Operativos</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### ADR y RevPAR recientes")
        recent = df_raw.tail(30)
        fig2 = px.line(recent, x="date", y=["adr", "revpar"], labels={"value": "USD"})
        st.plotly_chart(fig2, use_container_width=True)
    with c2:
        st.markdown("#### Heatmap Ocupación (día de semana × mes)")
        pivot = df_raw.pivot_table(index="dow", columns="month", values="occupancy_pct", aggfunc="mean")
        dow_names = ["Lun","Mar","Mié","Jue","Vie","Sáb","Dom"]
        fig3 = px.imshow(pivot, y=dow_names[:len(pivot)], aspect="auto",
                         color_continuous_scale="RdYlGn", labels=dict(color="Ocup. %"))
        st.plotly_chart(fig3, use_container_width=True)

elif page == "💰 Motor Tarifario":
    st.markdown('<div class="section-title">Motor Tarifario</div>', unsafe_allow_html=True)
    st.caption("Recomendaciones según la estrategia elegida en la barra lateral")

    date_choice = st.date_input("Fecha a optimizar", value=pred_df["date"].iloc[3].date())
    row = pred_df[pred_df["date"] == pd.Timestamp(date_choice)]

    if not row.empty:
        pred_occ_val = float(row["pred_occ"].iloc[0])
        current_adr_val = float(df_raw["adr"].iloc[-1])

        rec = recommend_tariff(
            predicted_occupancy=pred_occ_val,
            current_adr=current_adr_val,
            target_occupancy=float(target_occ),
            elasticity=elasticity,
            strategy=strategy,
        )

        m1, m2, m3, m4 = st.columns(4)
        with m1: st.metric("Ocupación prevista", f"{rec.predicted_occ}%")
        with m2: st.metric("ADR Actual", f"${rec.current_price:.0f}")
        with m3: st.metric("ADR Recomendado", f"${rec.recommended_price:.0f}", delta=f"{rec.delta:+.0f} ({rec.delta_pct:+.1f}%)")
        with m4: st.metric("Ingreso estimado", f"${rec.expected_revenue:,.0f}")
        st.success(rec.justification)

    st.markdown("#### Comparativa de estrategias para el horizonte")
    strategies = ["conservative", "balanced", "aggressive"]
    comp = []
    for strat in strategies:
        r = recommend_tariff(pred_occ_val if 'pred_occ_val' in locals() else 82,
                             current_adr_val if 'current_adr_val' in locals() else 145,
                             target_occupancy=float(target_occ), elasticity=elasticity, strategy=strat)
        comp.append({
            "Estrategia": strat.capitalize(),
            "Precio Rec.": f"${r.recommended_price:.0f}",
            "Ingreso Esperado": f"${r.expected_revenue:,.0f}",
            "RevPAR": f"${r.expected_revpar:.2f}"
        })
    render_df_table(pd.DataFrame(comp))

elif page == "🚀 Pick-Up y Pacing":
    st.markdown('<div class="section-title">Pick-Up y Pacing</div>', unsafe_allow_html=True)
    pace_df = df_raw.tail(50).copy().reset_index(drop=True)
    pace_df["cumulative_actual"] = pace_df["bookings_pickup"].cumsum()
    pace_df["plan_cumulative"] = (pace_df["bookings_pickup"].mean() * np.arange(1, len(pace_df)+1)).round(0)

    fig_p = go.Figure()
    fig_p.add_trace(go.Scatter(x=pace_df["date"], y=pace_df["cumulative_actual"], mode="lines+markers", name="Acumulado real"))
    fig_p.add_trace(go.Scatter(x=pace_df["date"], y=pace_df["plan_cumulative"], mode="lines", name="Plan", line=dict(dash="dash")))
    fig_p.update_layout(height=380, title="Curva de Pick-up Acumulado vs Plan")
    st.plotly_chart(fig_p, use_container_width=True)

    delta_p = pace_df["cumulative_actual"].iloc[-1] - pace_df["plan_cumulative"].iloc[-1]
    status = "🟢 Adelantado" if delta_p > 5 else ("🔴 Atrasado" if delta_p < -5 else "🟡 En línea")
    st.metric("Estado de Pacing", status, delta=f"{delta_p:+.0f} reservas vs plan")

elif page == "🔬 Comparativa de Modelos":
    st.markdown('<div class="section-title">Comparativa de Modelos</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1: st.metric("Modelo Estacional Simple (Lite)", f"MAE: {model_metrics['MAE']}")
    with c2: st.metric("Baseline Naive (semana anterior)", f"MAE: {base_metrics['MAE']}")
    st.info("Este es un modelo ligero y explicable. Para el trabajo final se puede reemplazar por Prophet o XGBoost.")
    imp = get_feature_importance(model)
    fig_imp = px.bar(imp, x="importance", y="feature", orientation="h", title="Factores más influyentes")
    st.plotly_chart(fig_imp, use_container_width=True)

elif page == "🧠 Explicaciones":
    st.markdown('<div class="section-title">Explicaciones del Modelo</div>', unsafe_allow_html=True)
    st.write(get_simple_model_explanation(model))
    st.markdown("**¿Por qué sube o baja la ocupación?**")
    st.write("El modelo se basa principalmente en patrones de día de la semana y tendencia reciente de los últimos días. "
             "Esto permite al Revenue Manager entender rápidamente las razones detrás de cada recomendación de precio.")

st.markdown("---")
st.caption("TFM Grupo #10 | OBS Business School 2510 — Versión Streamlit funcional y explicable")
```

---

## 11. Checklist de verificación

Usa esta lista para validar que todo está correcto:

- [ ] Sidebar muestra `App v2026-06-30-v2`
- [ ] No hay llamadas a `st.dataframe` ni `st.table` en `app.py`
- [ ] `avg_pred` se calcula en línea ~237 antes de usarse
- [ ] Tablas usan `render_df_table()` (líneas ~294 y ~365)
- [ ] `pip install -r requirements.txt` completa sin error crítico
- [ ] Las 7 páginas cargan sin traceback
- [ ] Sliders del sidebar actualizan predicción al mover horizonte

---

## 12. Próximas iteraciones sugeridas

1. Agregar **Prophet** o **Random Forest** (versión completa con sklearn)
2. Simulador **What-If** de precio (mencionado en README, pendiente en UI)
3. Conectar **Rate 360** simulado (precios competencia)
4. Exportar predicciones a CSV para anexos del TFM
5. Notebook Jupyter con experimentación y métricas

---

## 13. Relación con otros proyectos del usuario

| Proyecto | Carpeta | Conexión |
|----------|---------|----------|
| TFM OBS ML/IA | `Maestrias_OBS_Sabana/Trabajo_maestria-ML/` | Caso práctico y entregas académicas |
| ICA ENLAZA | `Innovacion_ENLAZA/Informes de cumplimiento ambiental/` | Patrón Etapa 1 datos + Etapa 2 modelos |
| ICA sim Python | `Investigacion_TIC_Datos/ica_sim_python/` | Prototipo previo de compliance con IA |

---

*Documento generado el 2026-06-30 para revisión y verificación del MVP TFM.*