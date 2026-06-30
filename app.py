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

# Añadir raíz del proyecto al path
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

APP_VERSION = "2026-06-30-v3"  # v3: forecast al futuro real + sin data leakage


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
    # NOTA: con periods=900 el dataset termina ~2025-06-18, por eso ambos eventos
    # se sitúan DENTRO del rango (antes "2025-12-20" caía fuera y no se aplicaba).
    df = add_event_shock(df, "2024-07-15", occ_boost=0.15, adr_boost=40)
    df = add_event_shock(df, "2024-12-20", occ_boost=0.12, adr_boost=28)
    return df


@st.cache_data(show_spinner="Entrenando modelo de forecasting (versión ligera)...")
def train_forecast_model(df_feat: pd.DataFrame):
    X_train, X_test, y_train, y_test, train_df, test_df = train_test_split_time(df_feat, test_size=0.18)
    # IMPORTANTE: el modelo se entrena SOLO con train_df (sin fuga de datos).
    model = train_simple_seasonal_model(train_df)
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
# Se generan fechas FUTURAS reales (posteriores al último día con datos),
# no los últimos N días históricos como en la versión anterior.

last_date = df_raw["date"].max()
future_dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=horizon_days, freq="D")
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
                             name="Banda ±6 pp", line=dict(width=0)))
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
                             line=dict(width=0, color="rgba(14,165,233,0.3)"), name="Banda ±6 pp"))
    fig.update_layout(height=420, margin=dict(l=10,r=10,t=10,b=10),
                      xaxis_title="Fecha", yaxis_title="Ocupación %")
    st.plotly_chart(fig, use_container_width=True)

    render_df_table(
        pred_df.assign(**{"Ocupación %": pred_df["pred_occ"].round(1),
                          "Banda inf. (-6pp)": pred_df["lower"].round(1),
                          "Banda sup. (+6pp)": pred_df["upper"].round(1)})[["date", "Ocupación %", "Banda inf. (-6pp)", "Banda sup. (+6pp)"]]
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
        fig3 = px.imshow(pivot, y=[dow_names[i] for i in pivot.index], aspect="auto",
                         color_continuous_scale="RdYlGn", labels=dict(color="Ocup. %"))
        st.plotly_chart(fig3, use_container_width=True)

elif page == "💰 Motor Tarifario":
    st.markdown('<div class="section-title">Motor Tarifario</div>', unsafe_allow_html=True)
    st.caption("Recomendaciones según la estrategia elegida en la barra lateral")

    date_choice = st.date_input(
        "Fecha a optimizar",
        value=pred_df["date"].iloc[3].date(),
        min_value=pred_df["date"].min().date(),
        max_value=pred_df["date"].max().date(),
    )
    row = pred_df[pred_df["date"] == pd.Timestamp(date_choice)]

    current_adr_val = float(df_raw["adr"].iloc[-1])

    if not row.empty:
        pred_occ_val = float(row["pred_occ"].iloc[0])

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
    else:
        # La fecha elegida no está en el horizonte de predicción.
        pred_occ_val = avg_pred
        st.warning("La fecha seleccionada está fuera del horizonte de predicción. "
                   "Se usa la ocupación media prevista para la comparativa de abajo.")

    st.markdown("#### Comparativa de estrategias para la fecha seleccionada")
    strategies = ["conservative", "balanced", "aggressive"]
    comp = []
    for strat in strategies:
        r = recommend_tariff(
            predicted_occupancy=pred_occ_val,
            current_adr=current_adr_val,
            target_occupancy=float(target_occ),
            elasticity=elasticity,
            strategy=strat,
        )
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
    st.caption("Métricas calculadas sobre el set de test, con el modelo entrenado solo con datos de train (sin fuga de datos).")
    st.info("Este es un modelo ligero y explicable. Para el trabajo final se puede reemplazar por Prophet o XGBoost.")
    imp = get_feature_importance(model)
    fig_imp = px.bar(imp, x="importance", y="feature", orientation="h", title="Factores más influyentes (componentes reales del modelo)")
    st.plotly_chart(fig_imp, use_container_width=True)

elif page == "🧠 Explicaciones":
    st.markdown('<div class="section-title">Explicaciones del Modelo</div>', unsafe_allow_html=True)
    st.write(get_simple_model_explanation(model))
    st.markdown("**¿Por qué sube o baja la ocupación?**")
    st.write("El modelo se basa principalmente en patrones de día de la semana y tendencia reciente de los últimos días. "
             "Esto permite al Revenue Manager entender rápidamente las razones detrás de cada recomendación de precio.")

st.markdown("---")
st.caption("TFM Grupo #10 | OBS Business School 2510 — Versión Streamlit funcional y explicable")
