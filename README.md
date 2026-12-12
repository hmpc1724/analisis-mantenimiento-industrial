# Módulo 2 — Analista de Mantenimiento Industrial (SQL + Python + BI)

Proyecto práctico para dominar el análisis de **confiabilidad, fallas, tiempos de paro y costos de mantenimiento** sobre una planta procesadora/empacadora industrial (Jul–Dic 2026).

## Plan de 7 Días (Módulo 2)

- [x] **Día 1:** Estructura del proyecto, catálogo de equipos críticos y generación de datos (`mantenimiento.db` + CSVs).
- [x] **Día 2:** Consultas SQL de confiabilidad (**MTTR**, **MTBF**, **Disponibilidad %** y equipos sin fallas).
- [x] **Día 3:** Limpieza de registros en `pandas`, Pareto de modos de falla y matriz de criticidad.
- [x] **Día 4:** Análisis financiero: **Preventivo vs. Correctivo**, costo por hora de paro y backlog.
- [x] **Día 5:** Gráficas PNG ejecutivas + Reporte Excel automático con fórmulas.
- [x] **Día 6:** Dashboard Interactivo en **Streamlit** para Gerencia de Mantenimiento.
- [x] **Día 7:** `README.md` final con hallazgos, respaldo en GitHub y simulacro ejecutivo (2 minutos).

## Hallazgos Clave (Jul–Dic 2026)

1. **Impacto Económico Total:** `$4,646,365.60 MXN` (`$1,534,220.60` de gasto directo + `$3,112,145.00` en lucro cesante por paros).
2. **Operación Reactiva:** Solo `52.78%` de las órdenes son planificadas (Preventivo + Predictivo) y el `84.89%` del gasto directo se consume en emergencias correctivas (`$15,322.85` promedio vs. `$3,313.31` preventivo).
3. **Equipos Críticos:** `EQ-03` **Empacadora Automática L1** (`95.60%` disponibilidad, `15` fallas, `MTTR = 7.85 h`, `MTBF = 205.48 h`), seguido de `EQ-01` (`97.34%`) y `EQ-05` (`97.41%`).
4. **Pareto de Fallas:** **Falla Eléctrica** lidera horas perdidas (`128.4 h`), pero **Fuga / Sello** genera el mayor impacto económico (`$696,274.55`).
5. **Backlog:** `18` órdenes abiertas (`10.0%`) acumulando `64.9 h` pendientes.

## Cómo ejecutarlo

```bash
python3 python/01_generar_datos_mantenimiento.py
sqlite3 -header -column data/mantenimiento.db < sql/01_confiabilidad_mttr_mtbf.sql
python3 python/02_limpieza_y_confiabilidad.py
python3 python/03_analisis_financiero_mantenimiento.py
python3 python/04_reporte_excel_y_graficas.py
streamlit run python/05_dashboard_streamlit.py
```

## KPIs Clave que se calculan

- **MTTR (Mean Time To Repair):** Tiempo promedio de reparación por falla (`horas_paro / num_fallas`).
- **MTBF (Mean Time Between Failures):** Tiempo promedio operativo entre fallas (`(horas_disponibles - horas_paro_correctivo) / num_fallas`).
- **Disponibilidad (%):** `(horas_disponibles - horas_paro_total) / horas_disponibles * 100`.
- **Ratio Preventivo vs. Correctivo:** Porcentaje de órdenes y gasto destinado a mantenimiento planificado vs. emergencias.
