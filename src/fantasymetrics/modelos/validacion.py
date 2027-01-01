"""Mide cuánto se equivoca un modelo al predecir cada jornada solo con las anteriores.

Para ver el error de la referencia:
uv run --env-file .env python -m fantasymetrics.modelos.validacion

Solo lee la base y solo muestra agregados. No lee la temporada de la prueba final, que se usa una
única vez. Qué filas cuentan y qué métrica decide está en el apartado 6 de docs/requisitos.md.
"""

from collections.abc import Callable

import pandas as pd

from fantasymetrics.datos.migrar import conectar
from fantasymetrics.modelos.variables import JORNADAS, VARIABLES, calcular, leer

PRUEBA_FINAL = 2026
PRIMERA_JORNADA = 2
AUSENCIA_MAXIMA = 10
TOP = 10

# Recibe las filas del pasado, con su resultado, y las variables de la jornada, sin él.
# Devuelve los puntos esperados de cada fila de la jornada, con su mismo índice.
Modelo = Callable[[pd.DataFrame, pd.DataFrame], pd.Series]


def referencia(entrenamiento: pd.DataFrame, jornada: pd.DataFrame) -> pd.Series:
    """Media de sus últimos 5 partidos jugados por la proporción de las últimas 5 en que jugó.

    No aprende nada del entrenamiento.
    """
    return jornada["puntos_5"] * jornada["jugado_5"]


def validar(
    tabla: pd.DataFrame, modelo: Modelo, temporada: int, hasta: int = JORNADAS
) -> pd.DataFrame:
    """Predice una a una las jornadas, hasta esa incluida. Devuelve sus filas con `prediccion`.

    `tabla` es la de `calcular`. Solo se predicen las filas que cuentan para medir el error, pero
    se entrena con todas las anteriores. Quien no jugó ni puntuó tiene 0 puntos.
    """
    tabla = tabla[tabla["jugo"].notna()]
    cuentan = tabla[
        (tabla["temporada"] == temporada)
        & tabla["jornada"].between(PRIMERA_JORNADA, hasta)
        & (tabla["ausencia"] <= AUSENCIA_MAXIMA)
    ]
    predichas = []
    for numero, jornada in cuentan.groupby("jornada"):
        entrenamiento = pasado(tabla, temporada, numero)
        jornada = jornada.assign(
            puntos=jornada["puntos"].fillna(0),
            prediccion=modelo(entrenamiento, jornada[VARIABLES]),
        )
        if faltan := jornada["prediccion"].isna().sum():
            raise ValueError(f"jornada {numero} de {temporada}: {faltan} jugadores sin predicción")
        predichas.append(jornada)
    if not predichas:
        raise ValueError(f"No hay datos de {temporada}")
    return pd.concat(predichas)


def pasado(tabla: pd.DataFrame, temporada: int, jornada: int) -> pd.DataFrame:
    """Las filas de jornadas anteriores cuyo resultado se conoce: con ellas se entrena."""
    anteriores = (tabla["temporada"] < temporada) | (
        (tabla["temporada"] == temporada) & (tabla["jornada"] < jornada)
    )
    return tabla[anteriores & tabla["jugo"].notna()]


def medir(predichas: pd.DataFrame) -> pd.Series:
    """RMSE, que es el que decide, y MAE de todas las filas; acierto en el top 10 por jornada."""
    error = predichas["prediccion"] - predichas["puntos"]
    jornadas = predichas.groupby(["temporada", "jornada"])
    return pd.Series(
        {
            "RMSE": (error**2).mean() ** 0.5,
            "MAE": error.abs().mean(),
            "Top 10": pd.Series([_aciertos(jornada) for _, jornada in jornadas]).mean(),
        }
    )


def _aciertos(jornada: pd.DataFrame) -> float:
    """Proporción de los 10 mejores predichos que estuvo entre los 10 mejores reales.

    Si varios empatan por las últimas plazas del top, cuenta el acierto medio de todos ellos.
    """
    # Contra la nota del décimo: así valen todos los empatados con él.
    acierta = jornada["puntos"] >= jornada["puntos"].nlargest(TOP).min()
    mejores = jornada["prediccion"].nlargest(TOP)
    fijos = jornada["prediccion"] > mejores.min()
    empatados = jornada["prediccion"] == mejores.min()
    plazas = len(mejores) - fijos.sum()
    return (acierta[fijos].sum() + plazas * acierta[empatados].mean()) / len(mejores)


if __name__ == "__main__":
    with conectar() as conexion:
        conexion.read_only = True
        tabla = calcular(*leer(conexion, hasta=PRUEBA_FINAL - 1))
    medidas = {}
    for temporada in sorted(tabla["temporada"].unique()):
        predichas = validar(tabla, referencia, temporada)
        medidas[temporada] = medir(predichas)
        print(f"{temporada}: {len(predichas)} predicciones")
    print(pd.DataFrame(medidas).T.round(3).to_string())
