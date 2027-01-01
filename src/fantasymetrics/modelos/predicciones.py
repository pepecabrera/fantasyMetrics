"""Predice la próxima jornada y guarda el resultado. Una predicción guardada no cambia.

Para lanzarlo, con la fecha y la hora a la que empieza la jornada y su zona horaria:
uv run --env-file .env python -m fantasymetrics.modelos.predicciones 2020-09-12T14:00+02:00

La hora hay que darla porque la fuente no la tiene. Con la jornada empezada no guarda nada.
"""

import sys
from datetime import UTC, datetime

import psycopg

from fantasymetrics.datos.carga import sin_datos
from fantasymetrics.datos.controles import temporada_de
from fantasymetrics.datos.jornadas import cerradas
from fantasymetrics.datos.migrar import conectar
from fantasymetrics.modelos.esperados import predecir
from fantasymetrics.modelos.validacion import AUSENCIA_MAXIMA, pasado
from fantasymetrics.modelos.variables import JORNADAS, calcular, leer

MODELO = "arboles"
VERSION = "arboles-1"  # cambia el número si cambian las variables o los ajustes del modelo


def guardar(conexion: psycopg.Connection, temporada: int, inicio: datetime) -> tuple[int, int]:
    """Devuelve la jornada predicha y cuántas predicciones ha guardado."""
    if inicio.tzinfo is None:
        raise ValueError("la hora de inicio no tiene zona horaria, como +01:00")
    jornada = max(cerradas(conexion, temporada, datetime.now(UTC).date()), default=0) + 1
    if jornada > JORNADAS:
        raise ValueError(f"la temporada {temporada} ya ha terminado")
    if conexion.execute(
        "select 1 from predicciones where temporada = %s and jornada = %s limit 1",
        [temporada, jornada],
    ).fetchone():
        raise ValueError(f"la jornada {jornada} ya tiene predicciones, y no se cambian")

    tabla = calcular(*leer(conexion, hasta=temporada))
    activos = conexion.execute(
        "select fantasy_id from jugadores where temporada = %s and activo", [temporada]
    )
    filas = tabla[
        (tabla["temporada"] == temporada)
        & (tabla["jornada"] == jornada)
        & tabla["fantasy_id"].isin([id_ for (id_,) in activos])
        & (tabla["ausencia"] <= AUSENCIA_MAXIMA)
        # Si su partido se adelantó, el resultado ya se conoce: no sería una predicción.
        & tabla["jugo"].isna()
    ]
    if filas.empty:
        raise ValueError(f"no hay ningún jugador que predecir en la jornada {jornada}")
    predichas = predecir(MODELO, pasado(tabla, temporada, jornada), filas)

    ahora = datetime.now(UTC)
    if ahora >= inicio:
        raise ValueError(f"la jornada {jornada} ya ha empezado")
    with conexion.transaction(), conexion.cursor() as cursor:
        cursor.executemany(
            "insert into predicciones (temporada, fantasy_id, jornada, version_modelo, "
            "prob_jugar, puntos_si_juega, calculada) values (%s, %s, %s, %s, %s, %s, %s)",
            [
                (temporada, id_, jornada, VERSION, probabilidad, puntos, ahora)
                for id_, probabilidad, puntos in zip(
                    filas["fantasy_id"].tolist(),
                    predichas["prob_jugar"].tolist(),
                    predichas["puntos_si_juega"].tolist(),
                    strict=True,
                )
            ],
        )
    return jornada, len(filas)


if __name__ == "__main__":
    try:
        inicio = datetime.fromisoformat(sys.argv[1])
    except (IndexError, ValueError):
        raise SystemExit("Indica cuándo empieza la jornada, como 2020-09-12T14:00+02:00") from None
    try:
        with conectar() as conexion:
            jornada, cuantas = guardar(conexion, temporada_de(datetime.now(UTC).date()), inicio)
    except ValueError as error:
        raise SystemExit(f"No se ha guardado nada: {error}") from None
    except psycopg.Error as error:
        raise SystemExit(f"No se ha guardado nada: {sin_datos(error)}") from None
    print(f"Jornada {jornada}: {cuantas} predicciones guardadas")
