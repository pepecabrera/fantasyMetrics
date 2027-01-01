"""Aplica los archivos SQL pendientes, en orden.

Para lanzarlo: uv run --env-file .env python -m fantasymetrics.datos.migrar
"""

import os
from pathlib import Path

import psycopg

CARPETA_SQL = Path(__file__).parent / "sql"


def conectar() -> psycopg.Connection:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("Falta DATABASE_URL. Rellena .env y usa: uv run --env-file .env ...")
    # prepare_threshold: el pooler de Supabase puede no admitir sentencias preparadas.
    return psycopg.connect(url, prepare_threshold=None)


def migrar(conexion: psycopg.Connection) -> list[str]:
    """Aplica cada archivo una sola vez y devuelve los nombres de los aplicados."""
    # Todo en una transacción: si un archivo falla, la base se queda como estaba.
    with conexion.transaction():
        conexion.execute(
            "create table if not exists migraciones ("
            "nombre text primary key, aplicada_en timestamptz not null default now())"
        )
        conexion.execute("alter table migraciones enable row level security")
        hechas = {nombre for (nombre,) in conexion.execute("select nombre from migraciones")}
        nuevas = [f for f in sorted(CARPETA_SQL.glob("*.sql")) if f.name not in hechas]
        for archivo in nuevas:
            conexion.execute(archivo.read_bytes())
            conexion.execute("insert into migraciones (nombre) values (%s)", [archivo.name])
    return [f.name for f in nuevas]


if __name__ == "__main__":
    with conectar() as conexion:
        print("Aplicadas:", ", ".join(migrar(conexion)) or "ninguna, ya estaba al día")
