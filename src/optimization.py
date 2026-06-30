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
    rooms: int = 120,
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
