-- ============================================================================
-- Módulo 2 (Día 2): Confiabilidad en SQL — MTTR, MTBF y Disponibilidad (%)
-- Base de datos: data/mantenimiento.db
-- ============================================================================

-- 1. MTTR, MTBF y Disponibilidad por equipo (deduplicando órdenes primero)
WITH ot_limpias AS (
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY id_ot ORDER BY fecha_inicio_paro) AS rn
    FROM ordenes_trabajo_raw
),
ot_unicas AS (
    SELECT
        id_ot,
        id_equipo,
        horas_paro,
        TRIM(LOWER(tipo_mantenimiento)) AS tipo_limpio,
        modo_falla
    FROM ot_limpias
    WHERE rn = 1
)
SELECT
    e.id_equipo,
    e.nombre_equipo,
    e.criticidad,
    e.horas_programadas,
    COUNT(CASE WHEN o.tipo_limpio = 'correctivo' THEN o.id_ot END) AS total_fallas,
    ROUND(COALESCE(SUM(CASE WHEN o.tipo_limpio = 'correctivo' THEN o.horas_paro END), 0), 2) AS hrs_paro_correctivo,
    ROUND(COALESCE(SUM(o.horas_paro), 0), 2) AS hrs_paro_total,
    COALESCE(
        ROUND(AVG(CASE WHEN o.tipo_limpio = 'correctivo' THEN o.horas_paro END), 2),
        0
    ) AS mttr_horas,
    CASE
        WHEN COUNT(CASE WHEN o.tipo_limpio = 'correctivo' THEN o.id_ot END) = 0 THEN NULL
        ELSE ROUND(
            (e.horas_programadas - COALESCE(SUM(CASE WHEN o.tipo_limpio = 'correctivo' THEN o.horas_paro END), 0))
            / COUNT(CASE WHEN o.tipo_limpio = 'correctivo' THEN o.id_ot END),
            2
        )
    END AS mtbf_horas,
    ROUND(
        100.0 * (e.horas_programadas - COALESCE(SUM(o.horas_paro), 0)) / e.horas_programadas,
        2
    ) AS disponibilidad_pct
FROM equipos e
LEFT JOIN ot_unicas o
    ON e.id_equipo = o.id_equipo
GROUP BY e.id_equipo, e.nombre_equipo, e.criticidad, e.horas_programadas
ORDER BY disponibilidad_pct ASC;

-- 2. Pareto de Modos de Falla (solo fallas correctivas)
WITH ot_limpias AS (
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY id_ot ORDER BY fecha_inicio_paro) AS rn
    FROM ordenes_trabajo_raw
)
SELECT
    modo_falla,
    COUNT(*) AS total_fallas,
    ROUND(SUM(horas_paro), 2) AS horas_paro_perdidas,
    ROUND(AVG(horas_paro), 2) AS mttr_modo_hrs
FROM ot_limpias
WHERE rn = 1
  AND TRIM(LOWER(tipo_mantenimiento)) = 'correctivo'
GROUP BY modo_falla
ORDER BY horas_paro_perdidas DESC;
