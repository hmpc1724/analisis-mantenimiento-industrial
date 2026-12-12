"""Módulo 2 (Día 6) — Dashboard Interactivo de Mantenimiento en Streamlit.

Ejecutar con:
    streamlit run analisis-mantenimiento-industrial/python/05_dashboard_streamlit.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

st.set_page_config(
    page_title="Dashboard Mantenimiento Industrial",
    page_icon="⚙️",
    layout="wide",
)


@st.cache_data
def cargar_datos() -> tuple[pd.DataFrame, pd.DataFrame]:
    ordenes = pd.read_csv(DATA_DIR / "ordenes_limpias.csv")
    equipos = pd.read_csv(DATA_DIR / "equipos.csv")
    return ordenes, equipos


def main() -> None:
    st.title("⚙️ Dashboard de Mantenimiento Industrial (Jul–Dic 2026)")
    st.caption("Confiabilidad (MTTR, MTBF, Disponibilidad %), Preventivo vs Correctivo e Impacto Económico por Paro")

    ordenes, equipos = cargar_datos()

    st.sidebar.header("Filtros de Planta")
    areas = sorted(ordenes["area"].dropna().unique())
    criticidades = sorted(ordenes["criticidad"].dropna().unique())
    tipos = sorted(ordenes["tipo_mantenimiento"].dropna().unique())
    meses = sorted(ordenes["mes"].dropna().unique())

    area_sel = st.sidebar.multiselect("Área", areas, default=areas)
    crit_sel = st.sidebar.multiselect("Criticidad", criticidades, default=criticidades)
    tipo_sel = st.sidebar.multiselect("Tipo de Mantenimiento", tipos, default=tipos)
    mes_sel = st.sidebar.multiselect("Mes", meses, default=meses)

    filtrado = ordenes[
        ordenes["area"].isin(area_sel)
        & ordenes["criticidad"].isin(crit_sel)
        & ordenes["tipo_mantenimiento"].isin(tipo_sel)
        & ordenes["mes"].isin(mes_sel)
    ].copy()

    eq_filtrado = equipos[equipos["area"].isin(area_sel) & equipos["criticidad"].isin(crit_sel)].copy()
    corr = filtrado[filtrado["tipo_mantenimiento"] == "Correctivo"]

    # KPIs Globales
    hrs_prog = float(eq_filtrado["horas_programadas"].sum())
    hrs_paro_tot = float(filtrado["horas_paro"].sum())
    disp_global = ((hrs_prog - hrs_paro_tot) / hrs_prog * 100) if hrs_prog else 0.0
    mttr = float(corr["horas_paro"].mean()) if len(corr) else 0.0
    gasto_dir = float(filtrado["costo_directo"].sum())
    impacto_tot = float(filtrado["impacto_total"].sum())

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Disponibilidad Global", f"{disp_global:.2f}%")
    c2.metric("MTTR Correctivo", f"{mttr:.2f} hrs")
    c3.metric("Fallas Correctivas", f"{len(corr)}")
    c4.metric("Gasto Directo", f"${gasto_dir:,.0f}")
    c5.metric("Impacto Total (c/ Paro)", f"${impacto_tot:,.0f}")

    st.divider()

    col_izq, col_der = st.columns(2)

    with col_izq:
        st.subheader("Disponibilidad por Equipo vs Meta 97.5%")
        paro_eq = filtrado.groupby("id_equipo", as_index=False)["horas_paro"].sum()
        conf = eq_filtrado.merge(paro_eq, on="id_equipo", how="left").fillna({"horas_paro": 0.0})
        conf["disponibilidad_pct"] = (
            (conf["horas_programadas"] - conf["horas_paro"]) / conf["horas_programadas"] * 100
        )
        conf = conf.sort_values("disponibilidad_pct", ascending=True)

        fig, ax = plt.subplots(figsize=(6.5, 4.0))
        colores = [
            "#dc2626" if (r["criticidad"] == "A" and r["disponibilidad_pct"] < 97.5) else "#1d4ed8"
            for _, r in conf.iterrows()
        ]
        ax.barh(conf["nombre_equipo"], conf["disponibilidad_pct"], color=colores)
        ax.axvline(97.5, color="#f59e0b", linestyle="--", linewidth=1.4)
        ax.set_xlim(93.0, 100.2)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        st.pyplot(fig)

    with col_der:
        st.subheader("Costo Directo vs Lucro Cesante por Tipo")
        pt = (
            filtrado.groupby("tipo_mantenimiento", as_index=False)
            .agg(costo_directo=("costo_directo", "sum"), costo_paro=("costo_paro_estimado", "sum"))
        )
        fig2, ax2 = plt.subplots(figsize=(6.5, 4.0))
        x = range(len(pt))
        ax2.bar([i - 0.18 for i in x], pt["costo_directo"], width=0.36, label="Costo Directo", color="#1e3a8a")
        ax2.bar([i + 0.18 for i in x], pt["costo_paro"], width=0.36, label="Lucro Cesante", color="#ef4444")
        ax2.set_xticks(list(x))
        ax2.set_xticklabels(pt["tipo_mantenimiento"])
        ax2.legend()
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)
        fig2.tight_layout()
        st.pyplot(fig2)

    st.subheader("Órdenes Abiertas (Backlog — En Proceso)")
    backlog = filtrado[filtrado["estado"] == "En Proceso"][
        ["id_ot", "nombre_equipo", "tipo_mantenimiento", "modo_falla", "horas_paro", "tecnico", "impacto_total"]
    ]
    st.dataframe(backlog, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
