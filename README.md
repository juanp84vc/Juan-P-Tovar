# TFM Revenue Management MVP — LACDMX · Revenue Intelligence

Sistema Inteligente de Revenue Management para Hoteles (versión **LITE**, Streamlit).

**Institución:** OBS Business School — Máster en Machine Learning e IA
**Grupo:** #10 | Convocatoria 2510 · **Autor:** Juan Pablo Tovar
**Versión app:** `2026-06-30-v3`

## Qué hace

1. Genera datos sintéticos de un hotel (ocupación, ADR, RevPAR, pick-up).
2. Predice ocupación con un modelo estacional simple (sin scikit-learn).
3. Recomienda tarifas según elasticidad precio-demanda y estrategia.
4. Dashboard interactivo con 7 secciones.

## Estructura

```
TFM_RevenueManagement_MVP/
├── app.py                 # Dashboard Streamlit (punto de entrada)
├── requirements.txt
├── README.md
├── PROYECTO_TFM_RM.md     # Documentación detallada
├── CORRECCIONES.md        # Errores detectados y corregidos en la revisión
├── data/
│   └── generator.py       # Datos sintéticos del hotel
└── src/
    ├── forecasting.py     # Feature engineering + modelo
    └── optimization.py    # Motor de recomendación de tarifas
```

## Cómo ejecutar

```bash
pip install -r requirements.txt
streamlit run app.py
```

Abrir: http://localhost:8501

> Esta revisión corrigió varios errores de la versión original (predicción que no
> llegaba al futuro, fuga de datos en el entrenamiento, importancia de features
> inventada, un shock de evento fuera de rango, entre otros). El detalle completo
> está en [`CORRECCIONES.md`](./CORRECCIONES.md).
