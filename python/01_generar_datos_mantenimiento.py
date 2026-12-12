"""Módulo 2 (Día 1) — Generador reproducible de datos de Mantenimiento Industrial.

Crea data/mantenimiento.db (SQLite) y CSVs en data/ para analizar:
- Fallas, MTTR, MTBF, Disponibilidad (%)
- Costos de mantenimiento Preventivo vs Correctivo vs Predictivo
- Suciedad realista de captura (duplicados, espacios, nulos) para limpieza posterior.
"""

from __future__ import annotations

import csv
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "mantenimiento.db"

# (id_equipo, nombre, area, criticidad, horas_programadas_semestre, costo_hora_paro)
EQUIPOS = [
    ("EQ-01", "Compresor Principal Atlas", "Servicios Generales", "A", 3600, 4500.0),
    ("EQ-02", "Cuarto Frío #1", "Refrigeración", "A", 4320, 6200.0),
    ("EQ-03", "Empacadora Automática L1", "Empaque", "A", 3200, 3800.0),
    ("EQ-04", "Banda Transportadora Principal", "Producción", "B", 3200, 2100.0),
    ("EQ-05", "Caldera Vapor 150HP", "Servicios Generales", "A", 3600, 5000.0),
    ("EQ-06", "Selladora Térmica L2", "Empaque", "B", 3200, 1900.0),
    ("EQ-07", "Montacargas Eléctrico #2", "Almacén", "B", 2400, 950.0),
    ("EQ-08", "Chiller Proceso #2", "Refrigeración", "A", 4320, 4800.0),
    ("EQ-09", "Bomba Centrífuga Agua Helada", "Servicios Generales", "C", 3600, 800.0),
    ("EQ-10", "Tablero Eléctrico General", "Subestación", "A", 4320, 7500.0),  # Sin fallas correctivas (solo preventivo)
]

MODOS_FALLA = [
    "Falla Eléctrica",
    "Desgaste Mecánico",
    "Fuga / Sello",
    "Sobrecalentamiento",
    "Sensor / Instrumentación",
    "Lubricación Deficiente",
]

TECNICOS = ["Ing. Ramírez", "Téc. Morales", "Téc. López", "Ing. Castro"]


def generar_datos() -> None:
    """Genera CSVs y base SQLite para Jul–Dic 2026."""
    random.seed(101)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    inicio = datetime(2026, 7, 1, 6, 0)
    ordenes_raw: list[dict[str, object]] = []
    id_ot = 5001

    for _ in range(180):
        eq = random.choice(EQUIPOS)
        # EQ-10 solo recibe mantenimiento Preventivo o Predictivo (0 fallas correctivas)
        if eq[0] == "EQ-10":
            tipo = random.choices(["Preventivo", "Predictivo"], weights=[75, 25])[0]
        else:
            tipo = random.choices(["Correctivo", "Preventivo", "Predictivo"], weights=[48, 38, 14])[0]

        offset_dias = random.randint(0, 180)
        offset_horas = random.randint(0, 18)
        fecha_ini = inicio + timedelta(days=offset_dias, hours=offset_horas)

        if tipo == "Correctivo":
            duracion_hrs = round(random.uniform(1.5, 14.0), 1)
            modo = random.choice(MODOS_FALLA)
            costo_ref = round(random.uniform(1200.0, 18500.0), 2)
            costo_mo = round(duracion_hrs * random.uniform(450.0, 750.0), 2)
        elif tipo == "Preventivo":
            duracion_hrs = round(random.uniform(1.0, 4.5), 1)
            modo = "Rutina Programada"
            costo_ref = round(random.uniform(600.0, 4200.0), 2)
            costo_mo = round(duracion_hrs * 400.0, 2)
        else:
            duracion_hrs = round(random.uniform(0.5, 1.5), 1)
            modo = "Inspección / Termografía"
            costo_ref = 0.0
            costo_mo = round(duracion_hrs * 500.0, 2)

        fecha_fin = fecha_ini + timedelta(hours=duracion_hrs)

        # Suciedad realista en pocos registros
        tipo_sucio = tipo
        if random.random() < 0.08:
            tipo_sucio = random.choice([tipo.lower(), f" {tipo} ", tipo.upper()])

        costo_ref_val: float | None = costo_ref
        if id_ot in {5012, 5089, 5144}:
            costo_ref_val = None  # Nulo por captura incompleta

        estado = random.choices(["Cerrada", "En Proceso"], weights=[93, 7])[0]

        fila = {
            "id_ot": id_ot,
            "id_equipo": eq[0],
            "fecha_inicio_paro": fecha_ini.strftime("%Y-%m-%d %H:%M"),
            "fecha_fin_paro": fecha_fin.strftime("%Y-%m-%d %H:%M"),
            "horas_paro": duracion_hrs,
            "tipo_mantenimiento": tipo_sucio,
            "modo_falla": modo,
            "costo_refacciones": costo_ref_val,
            "costo_mano_obra": costo_mo,
            "tecnico": random.choice(TECNICOS),
            "estado": estado,
        }
        ordenes_raw.append(fila)

        # 3 duplicados intencionales
        if id_ot in {5025, 5077, 5130}:
            ordenes_raw.append(dict(fila))

        id_ot += 1

    # Guardar CSVs
    with (DATA_DIR / "equipos.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id_equipo", "nombre_equipo", "area", "criticidad", "horas_programadas", "costo_hora_paro"])
        w.writerows(EQUIPOS)

    campos_ot = [
        "id_ot", "id_equipo", "fecha_inicio_paro", "fecha_fin_paro", "horas_paro",
        "tipo_mantenimiento", "modo_falla", "costo_refacciones", "costo_mano_obra",
        "tecnico", "estado",
    ]
    with (DATA_DIR / "ordenes_trabajo_raw.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos_ot)
        w.writeheader()
        w.writerows(ordenes_raw)

    # Crear base SQLite
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE equipos (
                id_equipo TEXT PRIMARY KEY,
                nombre_equipo TEXT NOT NULL,
                area TEXT NOT NULL,
                criticidad TEXT NOT NULL,
                horas_programadas REAL NOT NULL,
                costo_hora_paro REAL NOT NULL
            );

            CREATE TABLE ordenes_trabajo_raw (
                id_ot INTEGER NOT NULL,
                id_equipo TEXT NOT NULL,
                fecha_inicio_paro TEXT NOT NULL,
                fecha_fin_paro TEXT NOT NULL,
                horas_paro REAL NOT NULL,
                tipo_mantenimiento TEXT NOT NULL,
                modo_falla TEXT NOT NULL,
                costo_refacciones REAL,
                costo_mano_obra REAL NOT NULL,
                tecnico TEXT NOT NULL,
                estado TEXT NOT NULL
            );
            """
        )
        cur.executemany("INSERT INTO equipos VALUES (?, ?, ?, ?, ?, ?)", EQUIPOS)
        cur.executemany(
            """
            INSERT INTO ordenes_trabajo_raw VALUES (
                :id_ot, :id_equipo, :fecha_inicio_paro, :fecha_fin_paro, :horas_paro,
                :tipo_mantenimiento, :modo_falla, :costo_refacciones, :costo_mano_obra,
                :tecnico, :estado
            )
            """,
            ordenes_raw,
        )
        conn.commit()

    print(f"Generado {DB_PATH} con {len(EQUIPOS)} equipos y {len(ordenes_raw)} órdenes de trabajo raw.")


if __name__ == "__main__":
    generar_datos()
