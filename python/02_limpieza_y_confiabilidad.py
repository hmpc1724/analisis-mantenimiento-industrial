"""Módulo 2 (Día 3) — Limpieza de datos y análisis de confiabilidad en pandas.

Lee data/mantenimiento.db, limpia duplicados, normaliza textos, imputa costos
nulos con la mediana por tipo de mantenimiento, calcula impacto de paro y
genera data/ordenes_limpias.csv junto con el Pareto de fallas y criticidad.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
DB_PATH = DATA_DIR / "mantenimiento.db"


def cargar_tablas(db_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Carga equipos y ordenes_trabajo_raw desde SQLite."""
    with sqlite3.connect(db_path) as conn:
        equipos = pd.read_sql_query("SELECT * FROM equipos", conn)
        ordenes_raw = pd.read_sql_query("SELECT * FROM ordenes_trabajo_raw", conn)
    return equipos, ordenes_raw


def limpiar_ordenes(
    ordenes_raw: pd.DataFrame,
    equipos: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Deduplica, normaliza textos, imputa nulos y calcula impacto económico."""
    auditoria = {"filas_raw": len(ordenes_raw)}

    df = ordenes_raw.drop_duplicates(subset=["id_ot"], keep="first").copy()
    auditoria["duplicados_eliminados"] = auditoria["filas_raw"] - len(df)

    df["tipo_mantenimiento"] = df["tipo_mantenimiento"].astype(str).str.strip().str.title()
    df["fecha_inicio_paro"] = pd.to_datetime(df["fecha_inicio_paro"])
    df["fecha_fin_paro"] = pd.to_datetime(df["fecha_fin_paro"])
    df["mes"] = df["fecha_inicio_paro"].dt.to_period("M").astype(str)

    auditoria["costos_nulos_imputados"] = int(df["costo_refacciones"].isna().sum())
    medianas_tipo = df.groupby("tipo_mantenimiento")["costo_refacciones"].transform("median")
    df["costo_refacciones"] = df["costo_refacciones"].fillna(medianas_tipo).round(2)

    df = df.merge(
        equipos[["id_equipo", "nombre_equipo", "area", "criticidad", "horas_programadas", "costo_hora_paro"]],
        on="id_equipo",
        how="left",
    )

    df["costo_directo"] = (df["costo_refacciones"] + df["costo_mano_obra"]).round(2)
    df["costo_paro_estimado"] = (df["horas_paro"] * df["costo_hora_paro"]).round(2)
    df["impacto_total"] = (df["costo_directo"] + df["costo_paro_estimado"]).round(2)
    return df, auditoria


def analizar_confiabilidad(ordenes: pd.DataFrame, equipos: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calcula matriz de criticidad por equipo y Pareto de modos de falla."""
    corr = ordenes[ordenes["tipo_mantenimiento"] == "Correctivo"].copy()

    paro_total = ordenes.groupby("id_equipo", as_index=False)["horas_paro"].sum().rename(
        columns={"horas_paro": "hrs_paro_total"}
    )
    corr_agg = corr.groupby("id_equipo", as_index=False).agg(
        total_fallas=("id_ot", "count"),
        hrs_paro_corr=("horas_paro", "sum"),
        mttr_hrs=("horas_paro", "mean"),
    )

    matriz = (
        equipos.merge(paro_total, on="id_equipo", how="left")
        .merge(corr_agg, on="id_equipo", how="left")
        .fillna({"hrs_paro_total": 0.0, "total_fallas": 0, "hrs_paro_corr": 0.0, "mttr_hrs": 0.0})
    )
    matriz["total_fallas"] = matriz["total_fallas"].astype(int)
    matriz["mttr_hrs"] = matriz["mttr_hrs"].round(2)
    matriz["mtbf_hrs"] = matriz.apply(
        lambda r: round((r["horas_programadas"] - r["hrs_paro_corr"]) / r["total_fallas"], 2)
        if r["total_fallas"] > 0
        else None,
        axis=1,
    )
    matriz["disponibilidad_pct"] = (
        (matriz["horas_programadas"] - matriz["hrs_paro_total"]) / matriz["horas_programadas"] * 100
    ).round(2)

    def clasificar_riesgo(row: pd.Series) -> str:
        if row["criticidad"] == "A" and row["disponibilidad_pct"] < 97.5:
            return "Crítico (Acción Inmediata)"
        if row["total_fallas"] >= 8 or row["disponibilidad_pct"] < 97.5:
            return "Alto Seguimiento"
        return "Controlado"

    matriz["estado_confiabilidad"] = matriz.apply(clasificar_riesgo, axis=1)
    matriz = matriz.sort_values("disponibilidad_pct", ascending=True)

    # Pareto de modos de falla (solo correctivos)
    pareto_fallas = (
        corr.groupby("modo_falla", as_index=False)
        .agg(
            fallas=("id_ot", "count"),
            hrs_perdidas=("horas_paro", "sum"),
            impacto_total=("impacto_total", "sum"),
        )
        .sort_values("hrs_perdidas", ascending=False)
    )
    total_hrs = pareto_fallas["hrs_perdidas"].sum()
    pareto_fallas["pct_acumulado_hrs"] = (
        (pareto_fallas["hrs_perdidas"].cumsum() / total_hrs) * 100
    ).round(2)

    return matriz, pareto_fallas


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    equipos, ordenes_raw = cargar_tablas(DB_PATH)
    ordenes_limpias, auditoria = limpiar_ordenes(ordenes_raw, equipos)

    ruta_limpia = DATA_DIR / "ordenes_limpias.csv"
    ordenes_limpias.to_csv(ruta_limpia, index=False, encoding="utf-8")

    matriz, pareto_fallas = analizar_confiabilidad(ordenes_limpias, equipos)

    print("=== AUDITORÍA DE LIMPIEZA ===")
    print(json.dumps(auditoria, indent=2, ensure_ascii=False))
    print("\n=== MATRIZ DE CONFIABILIDAD Y CRITICIDAD ===")
    print(
        matriz[
            ["id_equipo", "nombre_equipo", "criticidad", "total_fallas", "mttr_hrs", "mtbf_hrs", "disponibilidad_pct", "estado_confiabilidad"]
        ].to_string(index=False)
    )
    print("\n=== PARETO DE MODOS DE FALLA (CORRECTIVOS) ===")
    print(pareto_fallas.to_string(index=False))
    print(f"\nDataset limpio guardado en: {ruta_limpia}")


if __name__ == "__main__":
    main()
