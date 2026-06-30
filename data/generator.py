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
    - bookings_pickup (nuevas reservas ese día para fechas futuras - simplificado)
    - is_weekend
    - month
    - dow (day of week)
    - target_occ_next (ocupación del día siguiente, para modelado)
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
    """
    Añade un shock de demanda por evento (ej. congreso, festival).

    Nota: si `event_date` cae fuera del rango del dataset, la máscara queda vacía
    y el shock no se aplica. En ese caso emite un aviso para no fallar en silencio.
    """
    df = df.copy()
    event = pd.to_datetime(event_date)

    data_min, data_max = df["date"].min(), df["date"].max()
    if event < data_min - pd.Timedelta(days=window_days) or event > data_max + pd.Timedelta(days=window_days):
        # Aviso explícito: antes esto fallaba en silencio (el shock no se aplicaba).
        print(
            f"[add_event_shock] AVISO: '{event_date}' está fuera del rango de datos "
            f"({data_min.date()} → {data_max.date()}); el shock no se aplicó."
        )
        return df

    mask = (df["date"] >= event - pd.Timedelta(days=window_days)) & (df["date"] <= event + pd.Timedelta(days=window_days))
    df.loc[mask, "occupancy_pct"] = np.clip(df.loc[mask, "occupancy_pct"] + occ_boost * 100, 0, 100)
    df.loc[mask, "adr"] = (df.loc[mask, "adr"] + adr_boost).round(2)
    df.loc[mask, "revpar"] = (df.loc[mask, "occupancy_pct"] / 100 * df.loc[mask, "adr"]).round(2)
    return df
