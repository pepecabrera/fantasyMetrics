"""Tarea diaria: descarga la temporada actual y guarda lo nuevo y lo corregido.

Para lanzarla: uv run --env-file .env python -m fantasymetrics.diaria

Si algo falla no guarda nada, no reintenta y termina con error: GitHub avisa por correo.
"""

import os
from datetime import UTC, date, datetime

import httpx
import psycopg

from fantasymetrics.datos.carga import guardar, sin_datos
from fantasymetrics.datos.controles import temporada_de
from fantasymetrics.datos.descarga import descargar
from fantasymetrics.datos.jornadas import cerradas
from fantasymetrics.datos.lectura import leer
from fantasymetrics.datos.migrar import conectar


def actualizar(
    cliente: httpx.Client, clave: str, conexion: psycopg.Connection, hoy: date
) -> list[str]:
    """Devuelve lo que ha hecho, solo con recuentos: los registros de GitHub son públicos."""
    # shortcut: en julio la fuente puede no tener aún la temporada nueva, y la tarea fallaría.
    temporada = temporada_de(hoy)
    nuevas, corregidas = guardar(conexion, leer(descargar(cliente, clave, temporada), temporada))
    jornadas = cerradas(conexion, temporada, hoy)
    return [
        f"{temporada}: {nuevas} actuaciones nuevas y {corregidas} corregidas",
        f"Jornadas cerradas: {', '.join(map(str, jornadas)) or 'ninguna'}",
    ]


if __name__ == "__main__":
    clave = os.environ.get("AF_API_KEY")
    if not clave:
        raise SystemExit("Falta AF_API_KEY. Rellena .env y usa: uv run --env-file .env ...")
    try:
        # Primero la base: si no responde, no se gasta la petición.
        with conectar() as conexion, httpx.Client(timeout=60) as cliente:
            print("\n".join(actualizar(cliente, clave, conexion, datetime.now(UTC).date())))
    except (httpx.HTTPError, ValueError) as error:
        raise SystemExit(f"La tarea diaria se ha detenido: {error}") from None
    except psycopg.Error as error:
        raise SystemExit(f"La tarea diaria se ha detenido: {sin_datos(error)}") from None
