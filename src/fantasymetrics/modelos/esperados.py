"""Puntos esperados: la probabilidad de jugar por los puntos que haría si juega.

Hay dos candidatos, uno lineal y otro de árboles. Con 2025/26 se eligió el de árboles.

Para compararlos con la referencia en las dos temporadas:
uv run --env-file .env python -m fantasymetrics.modelos.esperados
"""

import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from fantasymetrics.datos.migrar import conectar
from fantasymetrics.modelos.validacion import (
    AUSENCIA_MAXIMA,
    Modelo,
    medir,
    referencia,
    validar,
)
from fantasymetrics.modelos.variables import VARIABLES, calcular, leer

# 2023/24 solo entrena: al empezarla no hay pasado del que aprender.
DESARROLLO, ELECCION = 2024, 2025


def _lineal(modelo):
    posicion = (OneHotEncoder(categories=[[1, 2, 3, 4]]), ["posicion"])
    return make_pipeline(
        make_column_transformer(posicion, remainder=StandardScaler()),
        modelo,
    )


# Árboles pequeños y lentos: la señal es débil y es fácil aprender ruido.
ARBOLES = {
    "max_iter": 120,
    "learning_rate": 0.05,
    "max_leaf_nodes": 8,
    "min_samples_leaf": 100,
    "l2_regularization": 10,
    "random_state": 0,
}

# Cada candidato: el modelo de la probabilidad de jugar y el de los puntos si juega.
CANDIDATOS = {
    "lineal": (_lineal(LogisticRegression(max_iter=1000)), _lineal(Ridge(alpha=10))),
    "arboles": (
        HistGradientBoostingClassifier(**ARBOLES),
        HistGradientBoostingRegressor(**ARBOLES),
    ),
}


def predecir(candidato: str, entrenamiento: pd.DataFrame, jornada: pd.DataFrame) -> pd.DataFrame:
    """Entrena con el pasado y devuelve `prob_jugar` y `puntos_si_juega` de cada fila."""
    probabilidad, puntos = CANDIDATOS[candidato]
    # Se aprende de filas como las que se predicen.
    pasado = entrenamiento[entrenamiento["ausencia"] <= AUSENCIA_MAXIMA]
    jugados = pasado[pasado["jugo"] == 1]
    probabilidad.fit(pasado[VARIABLES], pasado["jugo"])
    puntos.fit(jugados[VARIABLES], jugados["puntos"])
    return pd.DataFrame(
        {
            "prob_jugar": probabilidad.predict_proba(jornada[VARIABLES])[:, 1],
            "puntos_si_juega": puntos.predict(jornada[VARIABLES]),
        },
        index=jornada.index,
    )


def esperados(candidato: str) -> Modelo:
    return lambda entrenamiento, jornada: predecir(candidato, entrenamiento, jornada).prod(axis=1)


if __name__ == "__main__":
    with conectar() as conexion:
        conexion.read_only = True
        tabla = calcular(*leer(conexion, hasta=ELECCION))
    modelos = {"referencia": referencia} | {c: esperados(c) for c in CANDIDATOS}
    for temporada in (DESARROLLO, ELECCION):
        medidas = {nombre: medir(validar(tabla, m, temporada)) for nombre, m in modelos.items()}
        print(temporada, pd.DataFrame(medidas).T.round(3).to_string(), sep="\n")
