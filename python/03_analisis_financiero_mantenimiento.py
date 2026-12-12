"""Módulo 2 (Día 4) — Análisis financiero: Preventivo vs Correctivo y Backlog.

Consume data/ordenes_limpias.csv para evaluar:
- Costo directo vs costo de lucro cesante por paro
- Ratio de mantenimiento planificado (Preventivo + Predictivo) vs reactivo (Correctivo)
- Evolución mensual de costos y backlog (órdenes En Proceso).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"


def analizar_costos_y_backlog(ordenes: pd.DataFrame) -> dict[str, object]:
    """Calcula métricas financieras por tipo de mantenimiento, mes y backlog."""
    por_tipo = (
        ordenes.groupby("tipo_mantenimiento", as_index=False)
        .agg(
            ordenes=("id_ot", "count"),
            horas_paro=("horas_paro", "sum"),
            costo_refacciones=("costo_refacciones", "sum"),
            costo_mano_obra=("costo_mano_obra", "sum"),
            costo_directo=("costo_directo", "sum"),
            costo_paro=("costo_paro_estimado", "sum"),
            impacto_total=("impacto_total", "sum"),
        )
        .sort_values("impacto_total", ascending=False)
    )
    total_ordenes = int(por_tipo["ordenes"].sum())
    total_directo = float(por_tipo["costo_directo"].sum())
    total_impacto = float(por_tipo["impacto_total"].sum())

    por_tipo["pct_ordenes"] = (por_tipo["ordenes"] / total_ordenes * 100).round(2)
    por_tipo["pct_costo_directo"] = (por_tipo["costo_directo"] / total_directo * 100).round(2)

    planificadas = ordenes[ordenes["tipo_mantenimiento"].isin(["Preventivo", "Predictivo"])]
    reactivas = ordenes[ordenes["tipo_mantenimiento"] == "Correctivo"]

    ratio_plan_ordenes = round(len(planificadas) / len(ordenes) * 100, 2)
    ratio_plan_gasto = round(float(planificadas["costo_directo"].sum()) / total_directo * 100, 2)

    mensual = (
        ordenes.groupby("mes", as_index=False)
        .agg(
            ordenes=("id_ot", "count"),
            horas_paro=("horas_paro", "sum"),
            costo_directo=("costo_directo", "sum"),
            impacto_total=("impacto_total", "sum"),
        )
        .sort_values("mes")
    )

    backlog = ordenes[ordenes["estado"] == "En Proceso"].copy()
    backlog_resumen = {
        "ordenes_abiertas": int(len(backlog)),
        "pct_backlog": round(len(backlog) / len(ordenes) * 100, 2),
        "horas_estimadas_pendientes": round(float(backlog["horas_paro"].sum()), 2),
        "impacto_pendiente": round(float(backlog["impacto_total"].sum()), 2),
    }

    resumen = {
        "total_ordenes_unicas": total_ordenes,
        "costo_directo_total": round(total_directo, 2),
        "costo_paro_total": round(float(ordenes["costo_paro_estimado"].sum()), 2),
        "impacto_total_semestre": round(total_impacto, 2),
        "ratio_planificado_ordenes_pct": ratio_plan_ordenes,
        "ratio_reactivo_ordenes_pct": round(100.0 - ratio_plan_ordenes, 2),
        "ratio_planificado_gasto_pct": ratio_plan_gasto,
        "costo_promedio_correctivo": round(float(reactivas["costo_directo"].mean()), 2),
        "costo_promedio_preventivo": round(
            float(ordenes[ordenes["tipo_mantenimiento"] == "Preventivo"]["costo_directo"].mean()), 2
        ),
        "backlog": backlog_resumen,
    }
    return {
        "resumen": resumen,
        "por_tipo": por_tipo,
        "mensual": mensual,
        "backlog_df": backlog,
    }


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ordenes = pd.read_csv(DATA_DIR / "ordenes_limpias.csv")
    resultados = analizar_costos_y_backlog(ordenes)

    with (OUTPUT_DIR / "kpis_mantenimiento.json").open("w", encoding="utf-8") as f:
        json.dump(resultados["resumen"], f, indent=2, ensure_ascii=False)

    print("=== RESUMEN FINANCIERO DE MANTENIMIENTO ===")
    print(json.dumps(resultados["resumen"], indent=2, ensure_ascii=False))
    print("\n=== DESGLOSE POR TIPO DE MANTENIMIENTO ===")
    print(
        resultados["por_tipo"][
            ["tipo_mantenimiento", "ordenes", "pct_ordenes", "horas_paro", "costo_directo", "costo_paro", "impacto_total"]
        ].to_string(index=False)
    )
    print("\n=== EVOLUCIÓN MENSUAL DE COSTOS ===")
    print(resultados["mensual"].to_string(index=False))


if __name__ == "__main__":
    main()
