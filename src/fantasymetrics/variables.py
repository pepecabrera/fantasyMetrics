"""Variables de cada jugador en cada jornada, calculadas solo con jornadas anteriores.

Todo el historial se une con `_antes`: es lo que impide usar datos futuros.
Si falta el historial, la variable queda vacía, nunca a cero.
"""

import pandas as pd
import psycopg

JORNADAS = 38

VARIABLES = [
    # Medias de los últimos partidos que jugó.
    *("puntos_5", "puntos_10", "puntos_20", "minutos_jugados_10"),
    "partidos",  # cuántos jugó antes: dice cuánto fiarse de esas medias
    # De las últimas jornadas, las jugara o no.
    *("jugado_5", "jugado_10", "minutos_5"),
    "ausencia",  # jornadas desde la última que jugó: 1 es la anterior
    "posicion",
]


def leer(conexion: psycopg.Connection, hasta: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Jugadores y actuaciones hasta esa temporada, incluida. Los entrenadores no se predicen."""
    jugadores = _consultar(
        conexion,
        "select temporada, fantasy_id, jugador_id, posicion, equipo_id from jugadores "
        "where posicion <> 5 and temporada <= %s",
        hasta,
    )
    actuaciones = _consultar(
        conexion,
        "select temporada, fantasy_id, jornada, puntos, minutos from actuaciones "
        "join jugadores using (temporada, fantasy_id) where posicion <> 5 and temporada <= %s",
        hasta,
    )
    return jugadores, actuaciones


def calcular(jugadores: pd.DataFrame, actuaciones: pd.DataFrame) -> pd.DataFrame:
    """Una fila por jugador y jornada, con sus `VARIABLES` y su resultado (`jugo` y `puntos`).

    `jugo` queda vacío si no se sabe: no tiene puntos y su equipo aún no ha jugado la jornada.
    Esas filas reciben variables, pero no cuentan como historial.

    shortcut: el orden es el número de jornada, porque la fuente no da fechas. Un partido aplazado
    cuenta como pasado de las jornadas siguientes aunque se jugara después; cambiarlo si las hay.
    """
    filas = _filas(jugadores, actuaciones)
    historial = filas[filas["jugo"].notna()].sort_values("orden")
    jugados = historial[historial["jugo"] == 1]
    for historia in (_forma(jugados), _participacion(historial)):
        filas = _antes(filas, historia)
    filas["ausencia"] = filas["orden"] - filas["ultima_jugada"]

    claves = ["temporada", "jornada", "fantasy_id"]
    columnas = [*claves, "jugador_id", "jugo", "puntos", *VARIABLES]
    return filas.sort_values(claves, ignore_index=True)[columnas]


def _antes(filas: pd.DataFrame, historia: pd.DataFrame) -> pd.DataFrame:
    """Añade a cada fila lo último que se sabía de la persona antes de esa jornada."""
    return pd.merge_asof(
        filas.sort_values("orden"),
        historia.sort_values("orden"),
        on="orden",
        by="persona",
        allow_exact_matches=False,
    )


def _consultar(conexion: psycopg.Connection, consulta: str, hasta: int) -> pd.DataFrame:
    cursor = conexion.execute(consulta, [hasta])
    return pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])


def _filas(jugadores: pd.DataFrame, actuaciones: pd.DataFrame) -> pd.DataFrame:
    """Todas las combinaciones de jugador y jornada: la base solo tiene las que dieron puntos."""
    filas = jugadores.merge(pd.DataFrame({"jornada": range(1, JORNADAS + 1)}), how="cross")
    claves = ["temporada", "fantasy_id", "jornada"]
    filas = filas.merge(actuaciones, how="left", on=claves, validate="one_to_one")
    filas["orden"] = filas["temporada"] * JORNADAS + filas["jornada"]

    # Sin jugador_id, es una persona distinta en cada temporada: no se une por el nombre.
    sin_id = filas["temporada"].astype(str) + "-" + filas["fantasy_id"].astype(str)
    filas["persona"] = (
        filas["jugador_id"].astype("Int64").astype("str").where(filas["jugador_id"].notna(), sin_id)
    )

    # Un equipo ha jugado la jornada si al menos 11 de sus jugadores tienen puntos en ella.
    con_puntos = filas.groupby(["orden", "equipo_id"])["puntos"].transform("count")
    se_sabe = filas["puntos"].notna() | (con_puntos >= 11)
    # Jugar es tener minutos, no puntos: un suplente amonestado puntúa sin jugar.
    filas["jugo"] = (filas["minutos"] >= 1).astype(float).where(se_sabe)
    return filas


def _media(historia: pd.DataFrame, columna: str, n: int) -> pd.Series:
    """Media de las últimas `n` filas de cada persona, o de las que haya. Va ordenada."""
    medias = historia.groupby("persona")[columna].rolling(n, min_periods=1).mean()
    return medias.droplevel(0)


def _forma(jugados: pd.DataFrame) -> pd.DataFrame:
    return jugados[["persona", "orden"]].assign(
        puntos_5=_media(jugados, "puntos", 5),
        puntos_10=_media(jugados, "puntos", 10),
        puntos_20=_media(jugados, "puntos", 20),
        minutos_jugados_10=_media(jugados, "minutos", 10),
        partidos=jugados.groupby("persona").cumcount() + 1,
        ultima_jugada=jugados["orden"],
    )


def _participacion(historial: pd.DataFrame) -> pd.DataFrame:
    historial = historial.assign(minutos=historial["minutos"].fillna(0))
    return historial[["persona", "orden"]].assign(
        jugado_5=_media(historial, "jugo", 5),
        jugado_10=_media(historial, "jugo", 10),
        minutos_5=_media(historial, "minutos", 5),
    )
