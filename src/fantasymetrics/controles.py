"""Comprueba lo que hay guardado. Solo lee la base y solo muestra recuentos.

Para lanzarlo: uv run --env-file .env python -m fantasymetrics.controles
"""

from datetime import date

import psycopg

from fantasymetrics.migrar import conectar

# Un equipo ha jugado una jornada si al menos 11 de sus jugadores tienen puntos en ella.
RESUMEN = """
    with jugado as (
        select temporada, jornada, equipo_id
        from actuaciones join jugadores using (temporada, fantasy_id)
        where posicion <> 5
        group by temporada, jornada, equipo_id having count(*) >= 11
    ), completa as (
        select temporada, jornada from jugado group by temporada, jornada having count(*) = 20
    )
    select temporada,
        (select count(*) from jugadores j where j.temporada = t.temporada),
        (select count(*) from actuaciones a where a.temporada = t.temporada),
        (select count(*) from completa c where c.temporada = t.temporada),
        (select count(*) from actuaciones a where a.temporada = t.temporada
            and a.puntos <> (select sum((v ->> 1)::int) from jsonb_each(a.desglose) d(k, v)))
    from temporadas t order by temporada
"""


def temporada_de(dia: date) -> int:
    """Año de inicio de la temporada. Cambia en julio."""
    return dia.year - (dia.month < 7)


def controlar(conexion: psycopg.Connection, hoy: date) -> tuple[list[str], list[str]]:
    """Devuelve una línea por temporada y los problemas encontrados."""
    lineas, problemas = [], []
    for temporada, jugadores, actuaciones, completas, no_suman in conexion.execute(RESUMEN):
        lineas.append(
            f"{temporada}: {jugadores} jugadores, {actuaciones} actuaciones, "
            f"{completas} jornadas completas"
        )
        if no_suman:
            problemas.append(f"{temporada}: {no_suman} desgloses que no suman los puntos")
        if temporada < temporada_de(hoy) and completas < 38:
            problemas.append(f"{temporada}: faltan {38 - completas} jornadas completas")
    return lineas, problemas


if __name__ == "__main__":
    with conectar() as conexion:
        conexion.read_only = True
        lineas, problemas = controlar(conexion, date.today())
    print("\n".join(lineas) or "La base está vacía")
    if problemas:
        raise SystemExit("Problemas:\n" + "\n".join(problemas))
    print("Sin problemas")
