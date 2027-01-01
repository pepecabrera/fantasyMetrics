"""Comprueba lo que hay guardado. Solo lee la base y solo muestra recuentos.

Para lanzarlo: uv run --env-file .env python -m fantasymetrics.datos.controles

Un error es algo que no debe pasar y hace que el programa termine con fallo. Un aviso es un hueco
de la fuente: los datos que hay son correctos, pero faltan jugadores.
"""

from datetime import date

import psycopg

from fantasymetrics.datos.migrar import conectar

# Un equipo ha jugado una jornada si al menos 11 de sus jugadores tienen puntos en ella.
# Entre todos reparten 990 minutos por partido, algo menos si hay expulsiones.
RESUMEN = """
    with equipo_jornada as (
        select temporada, jornada, equipo_id, count(*) >= 11 as once, sum(minutos) as minutos
        from actuaciones join jugadores using (temporada, fantasy_id)
        where posicion <> 5
        group by temporada, jornada, equipo_id
    ), por_jornada as (
        select temporada, count(*) as equipos, count(*) filter (where once) as con_once,
            sum(minutos) as minutos
        from equipo_jornada group by temporada, jornada
    ), resumen as (
        select temporada, count(*) filter (where equipos = 20) as con_todos,
            count(*) filter (where con_once = 20) as completas,
            sum(equipos - con_once) as sin_once,
            round(100 * sum(minutos) / (990 * sum(equipos)), 1) as minutos
        from por_jornada group by temporada
    )
    select temporada,
        (select count(*) from jugadores j where j.temporada = t.temporada),
        (select count(*) from actuaciones a where a.temporada = t.temporada),
        (select count(*) from actuaciones a where a.temporada = t.temporada
            and a.puntos <> (select sum((v ->> 1)::int) from jsonb_each(a.desglose) d(k, v))),
        coalesce(con_todos, 0), coalesce(completas, 0), coalesce(sin_once, 0), coalesce(minutos, 0)
    from temporadas t left join resumen using (temporada) order by temporada
"""


def temporada_de(dia: date) -> int:
    """Año de inicio de la temporada. Cambia en julio."""
    return dia.year - (dia.month < 7)


def controlar(conexion: psycopg.Connection, hoy: date) -> tuple[list[str], list[str], list[str]]:
    """Devuelve una línea por temporada, los avisos y los errores."""
    lineas, avisos, errores = [], [], []
    for fila in conexion.execute(RESUMEN):
        temporada, jugadores, actuaciones, no_suman, con_todos, completas, sin_once, minutos = fila
        lineas.append(
            f"{temporada}: {jugadores} jugadores, {actuaciones} actuaciones, "
            f"{completas} jornadas completas, {minutos} % de los minutos"
        )
        if no_suman:
            errores.append(f"{temporada}: {no_suman} desgloses que no suman los puntos")
        # En la temporada actual es normal que queden jornadas por jugar o a medias.
        if temporada == temporada_de(hoy):
            continue
        if con_todos < 38:
            errores.append(f"{temporada}: {38 - con_todos} jornadas sin los 20 equipos")
        if sin_once:
            avisos.append(f"{temporada}: {sin_once} veces un equipo tiene menos de 11 jugadores")
    return lineas, avisos, errores


if __name__ == "__main__":
    with conectar() as conexion:
        conexion.read_only = True
        lineas, avisos, errores = controlar(conexion, date.today())
    print("\n".join(lineas) or "La base está vacía")
    print("Avisos:", *(avisos or ["ninguno"]), sep="\n  ")
    print("Errores:", *(errores or ["ninguno"]), sep="\n  ")
    if errores:
        raise SystemExit(1)
