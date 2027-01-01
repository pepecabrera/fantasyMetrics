"""Carga en la base temporadas ya descargadas. Repetirlo no cambia nada.

Para lanzarla: uv run --env-file .env python -m fantasymetrics.datos.carga 2023 2024
"""

import sys

import psycopg
from psycopg.types.json import Jsonb

from fantasymetrics.datos.descarga import CARPETA
from fantasymetrics.datos.lectura import Temporada, leer
from fantasymetrics.datos.migrar import conectar


def guardar(conexion: psycopg.Connection, t: Temporada) -> tuple[int, int]:
    """Guarda solo lo nuevo o corregido y devuelve cuántas actuaciones son de cada tipo.

    O entra todo o no entra nada.
    """
    with conexion.transaction():
        fila = conexion.execute(
            "insert into temporadas values (%s, %s, %s) on conflict (temporada) do update set "
            "puntos_actualizados = excluded.puntos_actualizados, "
            "ultima_descarga = excluded.ultima_descarga "
            "where temporadas.ultima_descarga <= excluded.ultima_descarga returning temporada",
            [t.temporada, t.puntos_actualizados, t.ultima_descarga],
        ).fetchone()
        if not fila:
            raise ValueError(f"Temporada {t.temporada}: la base ya tiene una descarga más nueva")

        conexion.execute(
            "insert into equipos select * "
            "from jsonb_to_recordset(%s) as x(equipo_id integer, nombre text) "
            "on conflict (equipo_id) do update set nombre = excluded.nombre "
            "where equipos.nombre <> excluded.nombre",
            [Jsonb(t.equipos)],
        )
        conexion.execute(
            "insert into jugadores as j select %s, x.* from jsonb_to_recordset(%s) as x("
            "fantasy_id integer, jugador_id integer, nombre text, posicion smallint, "
            "equipo_id integer, activo boolean) "
            "on conflict (temporada, fantasy_id) do update set jugador_id = excluded.jugador_id, "
            "nombre = excluded.nombre, posicion = excluded.posicion, "
            "equipo_id = excluded.equipo_id, activo = excluded.activo "
            "where j is distinct from excluded",
            [t.temporada, Jsonb(t.jugadores)],
        )
        # «corregida» solo queda vacía en las filas que se acaban de crear.
        nuevas = conexion.execute(
            "insert into actuaciones as a "
            "(temporada, fantasy_id, jornada, puntos, minutos, desglose) "
            "select %s, x.* from jsonb_to_recordset(%s) as x(fantasy_id integer, "
            "jornada smallint, puntos smallint, minutos smallint, desglose jsonb) "
            "on conflict (temporada, fantasy_id, jornada) do update set puntos = excluded.puntos, "
            "minutos = excluded.minutos, desglose = excluded.desglose, corregida = now() "
            "where (a.puntos, a.minutos, a.desglose) "
            "is distinct from (excluded.puntos, excluded.minutos, excluded.desglose) "
            "returning corregida is null",
            [t.temporada, Jsonb(t.actuaciones)],
        ).fetchall()

        # Nada se borra solo: si faltan datos ya guardados, la respuesta puede venir incompleta.
        (guardadas,) = conexion.execute(
            "select count(*) from actuaciones where temporada = %s", [t.temporada]
        ).fetchone()
        if guardadas != len(t.actuaciones):
            raise ValueError(
                f"Temporada {t.temporada}: faltan {guardadas - len(t.actuaciones)} actuaciones "
                "que ya estaban guardadas"
            )
    corregidas = sum(not nueva for (nueva,) in nuevas)
    return len(nuevas) - corregidas, corregidas


def sin_datos(error: psycopg.Error) -> str:
    """El mensaje de Postgres puede incluir la fila entera o la dirección de la base."""
    return f"{type(error).__name__} {error.diag.constraint_name or ''}".strip()


if __name__ == "__main__":
    temporadas = sys.argv[1:]
    if not temporadas or not all(t.isdigit() for t in temporadas):
        raise SystemExit("Indica las temporadas por su año de inicio, por ejemplo 2023 2024")
    with conectar() as conexion:
        for temporada in map(int, temporadas):
            try:
                contenido = (CARPETA / f"temporada-{temporada}.json").read_bytes()
                nuevas, corregidas = guardar(conexion, leer(contenido, temporada))
            except (ValueError, FileNotFoundError) as error:
                raise SystemExit(f"No se ha cargado {temporada}: {error}") from None
            except psycopg.Error as error:
                raise SystemExit(f"No se ha cargado {temporada}: {sin_datos(error)}") from None
            print(f"{temporada}: {nuevas} actuaciones nuevas y {corregidas} corregidas")
