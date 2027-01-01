"""Prueba final del modelo elegido, con las reglas del apartado 6 de docs/requisitos.md.

Se hace una sola vez. El resultado está en docs/fases.md. Se lanzó con:
uv run --env-file .env python -m fantasymetrics.modelos.prueba_final
"""

import pandas as pd
import psycopg

from fantasymetrics.datos.migrar import conectar
from fantasymetrics.modelos.esperados import esperados
from fantasymetrics.modelos.validacion import (
    PRIMERA_JORNADA,
    PRUEBA_FINAL,
    medir,
    referencia,
    validar,
)
from fantasymetrics.modelos.variables import calcular, leer

ULTIMA_JORNADA = 17


def probar(conexion: psycopg.Connection, temporada: int) -> None:
    """Muestra el error del modelo y el de la referencia en las mismas filas. Solo agregados."""
    tabla = calcular(*leer(conexion, hasta=temporada))
    modelos = {"referencia": referencia, "arboles": esperados("arboles")}
    predichas = {n: validar(tabla, m, temporada, ULTIMA_JORNADA) for n, m in modelos.items()}

    # Antes de enseñar ninguna medida: si esto falla, la prueba se puede repetir.
    base, modelo = predichas.values()
    assert base.index.equals(modelo.index)
    jornadas = list(range(PRIMERA_JORNADA, ULTIMA_JORNADA + 1))
    assert sorted(modelo["jornada"].unique()) == jornadas

    por_jornada = pd.DataFrame(
        {
            n: p.groupby("jornada")[["prediccion", "puntos"]].apply(_rmse)
            for n, p in predichas.items()
        }
    )
    gana = (por_jornada["arboles"] < por_jornada["referencia"]).sum()
    print(f"{temporada}: {len(modelo)} predicciones en {len(jornadas)} jornadas")
    print(pd.DataFrame({n: medir(p) for n, p in predichas.items()}).T.round(3).to_string())
    print(f"El modelo mejora a la referencia en {gana} de {len(jornadas)} jornadas")
    print(f"Su RMSE por jornada va de {por_jornada['arboles'].min():.2f}", end=" ")
    print(f"a {por_jornada['arboles'].max():.2f}")


def _rmse(filas: pd.DataFrame) -> float:
    return ((filas["prediccion"] - filas["puntos"]) ** 2).mean() ** 0.5


if __name__ == "__main__":
    with conectar() as conexion:
        conexion.read_only = True
        probar(conexion, PRUEBA_FINAL)
