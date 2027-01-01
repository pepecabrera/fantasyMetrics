"""Sabe qué jornadas se han cerrado. Solo lee la base."""

from datetime import date

import psycopg

# Un equipo entra en una jornada cuando se guarda el undécimo de sus jugadores con puntos. Una
# corrección posterior no cuenta, porque no cambia «guardada». Se comparan días y no horas: la
# tarea no se lanza siempre en el mismo minuto.
CERRADAS = """
    with equipo_jornada as (
        select jornada, (array_agg(guardada order by guardada))[11] as entro
        from actuaciones join jugadores using (temporada, fantasy_id)
        where temporada = %(temporada)s and posicion <> 5
        group by jornada, equipo_id having count(*) >= 11
    )
    select jornada from equipo_jornada group by jornada
    having count(*) = 20
        or (count(*) >= 10 and (max(entro) at time zone 'UTC')::date <= %(hoy)s::date - 2)
    order by jornada
"""


def cerradas(conexion: psycopg.Connection, temporada: int, hoy: date) -> list[int]:
    """Jornadas en las que han jugado los 20 equipos, o al menos 10 y ninguno más en dos días."""
    filas = conexion.execute(CERRADAS, {"temporada": temporada, "hoy": hoy})
    return [jornada for (jornada,) in filas]
