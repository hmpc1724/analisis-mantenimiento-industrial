"""Módulo 2 (Día 5) — Gráficas PNG ejecutivas y Reporte Excel de Mantenimiento.

Consume data/ordenes_limpias.csv y data/equipos.csv para generar:
- 3 gráficas PNG en output/
- Libro Excel multi-hoja (output/reporte_mantenimiento.xlsx) con fórmulas dinámicas.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"


def construir_tablas(ordenes: pd.DataFrame, equipos: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Construye las tablas agregadas de confiabilidad, pareto y costos."""
    corr = ordenes[ordenes["tipo_mantenimiento"] == "Correctivo"]

    paro_tot = ordenes.groupby("id_equipo", as_index=False)["horas_paro"].sum().rename(
        columns={"horas_paro": "hrs_paro_total"}
    )
    corr_agg = corr.groupby("id_equipo", as_index=False).agg(
        total_fallas=("id_ot", "count"),
        hrs_paro_corr=("horas_paro", "sum"),
        mttr_hrs=("horas_paro", "mean"),
    )

    confiabilidad = (
        equipos.merge(paro_tot, on="id_equipo", how="left")
        .merge(corr_agg, on="id_equipo", how="left")
        .fillna({"hrs_paro_total": 0.0, "total_fallas": 0, "hrs_paro_corr": 0.0, "mttr_hrs": 0.0})
    )
    confiabilidad["total_fallas"] = confiabilidad["total_fallas"].astype(int)
    confiabilidad["mttr_hrs"] = confiabilidad["mttr_hrs"].round(2)
    confiabilidad["mtbf_hrs"] = confiabilidad.apply(
        lambda r: round((r["horas_programadas"] - r["hrs_paro_corr"]) / r["total_fallas"], 2)
        if r["total_fallas"] > 0
        else None,
        axis=1,
    )
    confiabilidad["disponibilidad_pct"] = (
        (confiabilidad["horas_programadas"] - confiabilidad["hrs_paro_total"])
        / confiabilidad["horas_programadas"]
        * 100
    ).round(2)
    confiabilidad = confiabilidad.sort_values("disponibilidad_pct", ascending=True)

    pareto = (
        corr.groupby("modo_falla", as_index=False)
        .agg(
            fallas=("id_ot", "count"),
            hrs_perdidas=("horas_paro", "sum"),
            impacto_total=("impacto_total", "sum"),
        )
        .sort_values("hrs_perdidas", ascending=False)
    )
    tot_h = pareto["hrs_perdidas"].sum()
    pareto["pct_acumulado"] = (pareto["hrs_perdidas"].cumsum() / tot_h * 100).round(2) if tot_h else 0.0

    por_tipo = (
        ordenes.groupby("tipo_mantenimiento", as_index=False)
        .agg(
            ordenes=("id_ot", "count"),
            horas_paro=("horas_paro", "sum"),
            costo_directo=("costo_directo", "sum"),
            costo_paro=("costo_paro_estimado", "sum"),
            impacto_total=("impacto_total", "sum"),
        )
        .sort_values("impacto_total", ascending=False)
    )

    return {
        "confiabilidad": confiabilidad,
        "pareto": pareto,
        "por_tipo": por_tipo,
    }


def generar_graficas(tablas: dict[str, pd.DataFrame]) -> None:
    """Genera las 3 gráficas ejecutivas PNG en output/."""
    plt.rcParams["axes.spines.top"] = False
    plt.rcParams["axes.spines.right"] = False

    # 1. Disponibilidad por Equipo vs Meta 97.5%
    conf = tablas["confiabilidad"]
    fig, ax = plt.subplots(figsize=(9, 5))
    colores = [
        "#dc2626" if (r["criticidad"] == "A" and r["disponibilidad_pct"] < 97.5) else "#1d4ed8"
        for _, r in conf.iterrows()
    ]
    bars = ax.barh(conf["nombre_equipo"], conf["disponibilidad_pct"], color=colores)
    ax.axvline(97.5, color="#f59e0b", linestyle="--", linewidth=1.5, label="Meta 97.5%")
    ax.set_xlim(93.5, 100.2)
    ax.set_title("Disponibilidad por Equipo (%) — Rojo: Criticidad A bajo meta", fontweight="bold")
    ax.set_xlabel("Disponibilidad (%)")
    for bar, val in zip(bars, conf["disponibilidad_pct"]):
        ax.text(val + 0.1, bar.get_y() + bar.get_height() / 2, f"{val:.2f}%", va="center", fontsize=8.5)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "01_disponibilidad_equipos.png", dpi=150)
    plt.close(fig)

    # 2. Pareto de Modos de Falla
    par = tablas["pareto"].sort_values("hrs_perdidas", ascending=True)
    fig, ax = plt.subplots(figsize=(9, 4.6))
    bars = ax.barh(par["modo_falla"], par["hrs_perdidas"], color="#0f766e")
    ax.set_title("Modos de Falla Correctivos: Horas Perdidas e Impacto Económico", fontweight="bold")
    ax.set_xlabel("Horas de Paro Perdidas")
    for bar, (_, r) in zip(bars, par.iterrows()):
        ax.text(
            r["hrs_perdidas"] + 1.5,
            bar.get_y() + bar.get_height() / 2,
            f"{r['hrs_perdidas']:.1f}h (${r['impacto_total']:,.0f})",
            va="center",
            fontsize=8.5,
        )
    ax.set_xlim(0, par["hrs_perdidas"].max() * 1.28)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "02_pareto_modos_falla.png", dpi=150)
    plt.close(fig)

    # 3. Costo Directo vs Lucro Cesante por Tipo de Mantenimiento
    pt = tablas["por_tipo"]
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    x = range(len(pt))
    w = 0.36
    ax.bar([i - w / 2 for i in x], pt["costo_directo"], width=w, label="Costo Directo", color="#1e3a8a")
    ax.bar([i + w / 2 for i in x], pt["costo_paro"], width=w, label="Lucro Cesante (Paro)", color="#ef4444")
    ax.set_xticks(list(x))
    ax.set_xticklabels(pt["tipo_mantenimiento"])
    ax.set_title("Impacto Financiero: Preventivo vs Correctivo vs Predictivo", fontweight="bold")
    ax.set_ylabel("MXN ($)")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "03_preventivo_vs_correctivo.png", dpi=150)
    plt.close(fig)


def generar_excel(ordenes: pd.DataFrame, tablas: dict[str, pd.DataFrame]) -> Path:
    """Genera libro Excel multi-hoja con fórmulas dinámicas."""
    ruta_xlsx = OUTPUT_DIR / "reporte_mantenimiento.xlsx"

    with pd.ExcelWriter(ruta_xlsx, engine="openpyxl") as writer:
        pd.DataFrame({"Indicador": [], "Valor": []}).to_excel(
            writer, sheet_name="Resumen_Ejecutivo", index=False
        )
        tablas["confiabilidad"].to_excel(writer, sheet_name="Confiabilidad_Equipos", index=False)
        tablas["pareto"].to_excel(writer, sheet_name="Pareto_Modos_Falla", index=False)
        tablas["por_tipo"].to_excel(writer, sheet_name="Costos_Por_Tipo", index=False)
        ordenes.to_excel(writer, sheet_name="Ordenes_Limpias", index=False)

    wb = load_workbook(ruta_xlsx)
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws_res = wb["Resumen_Ejecutivo"]
    ws_res["A1"] = "REPORTE EJECUTIVO DE MANTENIMIENTO INDUSTRIAL (JUL–DIC 2026)"
    ws_res["A1"].font = Font(size=13, bold=True, color="1E3A8A")
    ws_res["A3"] = "Indicador"
    ws_res["B3"] = "Valor"
    for cell in (ws_res["A3"], ws_res["B3"]):
        cell.fill = header_fill
        cell.font = header_font

    max_row = len(ordenes) + 1
    # Columnas en Ordenes_Limpias: E=horas_paro, F=tipo_mantenimiento, K=estado, R=costo_directo, S=costo_paro_estimado, T=impacto_total
    kpis = [
        ("Total Órdenes de Trabajo", f"=COUNTA(Ordenes_Limpias!A2:A{max_row})", "#,##0"),
        ("Fallas Correctivas", f'=COUNTIF(Ordenes_Limpias!F2:F{max_row},"Correctivo")', "#,##0"),
        ("Órdenes Preventivas", f'=COUNTIF(Ordenes_Limpias!F2:F{max_row},"Preventivo")', "#,##0"),
        ("Órdenes Abiertas (Backlog)", f'=COUNTIF(Ordenes_Limpias!K2:K{max_row},"En Proceso")', "#,##0"),
        ("MTTR Global Correctivos (hrs)", f'=IFERROR(AVERAGEIF(Ordenes_Limpias!F2:F{max_row},"Correctivo",Ordenes_Limpias!E2:E{max_row}),0)', "0.00"),
        ("Gasto Directo Total (MXN)", f"=SUM(Ordenes_Limpias!R2:R{max_row})", "$#,##0.00"),
        ("Lucro Cesante por Paro (MXN)", f"=SUM(Ordenes_Limpias!S2:S{max_row})", "$#,##0.00"),
        ("Impacto Total Semestre (MXN)", f"=SUM(Ordenes_Limpias!T2:T{max_row})", "$#,##0.00"),
    ]
    for idx, (nombre, formula, num_fmt) in enumerate(kpis, start=4):
        ws_res[f"A{idx}"] = nombre
        ws_res[f"B{idx}"] = formula
        ws_res[f"B{idx}"].number_format = num_fmt

    ws_res.column_dimensions["A"].width = 34
    ws_res.column_dimensions["B"].width = 22

    for hoja in ["Confiabilidad_Equipos", "Pareto_Modos_Falla", "Costos_Por_Tipo", "Ordenes_Limpias"]:
        ws = wb[hoja]
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
        for col in ws.columns:
            col_letter = col[0].column_letter
            max_len = max((len(str(c.value or "")) for c in col), default=10)
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 34)

    wb.save(ruta_xlsx)
    return ruta_xlsx


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ordenes = pd.read_csv(DATA_DIR / "ordenes_limpias.csv")
    equipos = pd.read_csv(DATA_DIR / "equipos.csv")

    tablas = construir_tablas(ordenes, equipos)
    generar_graficas(tablas)
    ruta_xlsx = generar_excel(ordenes, tablas)

    print(f"Gráficas PNG y Excel generados en: {OUTPUT_DIR}")
    print(f"Libro Excel: {ruta_xlsx}")


if __name__ == "__main__":
    main()
