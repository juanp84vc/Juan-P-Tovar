# Correcciones aplicadas — TFM Revenue Management MVP

Revisión de código del MVP. Se corrigieron los errores detectados en la versión
original documentada en `PROYECTO_TFM_RM.md`. Versión de la app: `2026-06-30-v3`.

## 🔴 Errores graves de lógica

| # | Archivo | Problema original | Corrección |
|---|---------|-------------------|------------|
| 1 | `app.py` | La "predicción" usaba `df_feat.tail(horizon_days)` → **fechas históricas**, no futuras. El forecast nunca llegaba al futuro. | Se generan fechas futuras reales con `pd.date_range(last_date + 1 día, periods=horizon_days)`. |
| 2 | `app.py` / `forecasting.py` | **Data leakage**: el modelo se entrenaba con `df_feat` completo (incluía el set de test), inflando el MAE. | El modelo se entrena solo con `train_df`. MAE pasó a ser realista (4.44 vs baseline 4.49). |
| 3 | `forecasting.py` | `get_feature_importance` devolvía valores **hardcodeados** de features que el modelo no usa. | Ahora calcula la importancia a partir de los componentes reales del modelo (patrón día de semana, tendencia, nivel base). |

## 🟠 Errores silenciosos

| # | Archivo | Problema | Corrección |
|---|---------|----------|------------|
| 4 | `app.py` / `generator.py` | `add_event_shock(df, "2025-12-20", ...)` caía **fuera del rango** de datos (terminan ~2025-06-17) → el shock no se aplicaba en silencio. | Evento movido a `2024-12-20` (dentro de rango) y `add_event_shock` ahora **avisa** si la fecha queda fuera. |
| 5 | `forecasting.py` | `predict_simple` tenía un parámetro muerto `recent_values`. | Eliminado. |

## 🟡 Inconsistencias / claims incorrectos

| # | Archivo | Problema | Corrección |
|---|---------|----------|------------|
| 6 | `app.py` / `forecasting.py` | Etiqueta **"IC 80%"** cuando la banda es ±6 pp fija. | Renombrado a "Banda ±6 pp" y documentado en el docstring de `predict_simple`. |
| 7 | `forecasting.py` | Anotación de tipo de `train_test_split_time` decía 4 DataFrames; retorna 6. | Anotación corregida a 6-tupla. |
| 8 | `generator.py` | Docstring mencionaba columna `bookings` (real: `bookings_pickup`). | Docstring corregido. |
| 9 | `app.py` | Motor Tarifario: si la fecha quedaba fuera del horizonte, la sección desaparecía sin aviso. | Ahora muestra un `st.warning` y usa la ocupación media prevista. `date_input` limita el rango a las fechas válidas. |

## Robustez adicional

- `app.py`: el heatmap usa `[dow_names[i] for i in pivot.index]` para mapear bien
  los días de semana presentes (antes asumía que el índice empezaba en 0 y era contiguo).
- `forecasting.py`: `evaluate` castea a `float` para evitar problemas de tipo.
- Se añadieron `data/__init__.py` y `src/__init__.py` para imports robustos.

## Verificación

```bash
pip install -r requirements.txt
streamlit run app.py
```

Smoke test de la lógica (sin Streamlit) ejecutado con éxito: datos, features,
split temporal, modelo sin leakage, fechas futuras, importancia de features y
motor tarifario, todo sin tracebacks.
