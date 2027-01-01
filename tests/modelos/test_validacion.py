import pandas as pd
import pytest

from fantasymetrics.modelos.validacion import medir, referencia, validar
from fantasymetrics.modelos.variables import VARIABLES

NADA = float("nan")


def tabla(*filas):
    """Filas de (temporada, jornada, puntos, jugo, ausencia), una por jugador."""
    datos = pd.DataFrame(filas, columns=["temporada", "jornada", "puntos", "jugo", "ausencia"])
    datos = datos.assign(puntos_5=6, jugado_5=0.4)
    return datos.reindex(columns=["temporada", "jornada", "puntos", "jugo", *VARIABLES])


LIGA = tabla(
    (2020, 38, 1, 1, 1),
    (2021, 1, 2, 1, 1),
    (2021, 2, 3, 1, 1),
    (2021, 2, 4, 1, NADA),  # debutante
    (2021, 3, 5, 1, 10),
    (2021, 3, 6, 1, 11),  # vuelve tras más de 10 jornadas
    (2021, 4, NADA, 0, 1),
    (2021, 4, -1, 0, 1),  # suplente amonestado
    (2021, 4, NADA, NADA, 1),  # su equipo aún no ha jugado
    (2022, 1, 9, 1, 1),
)


def cero(entrenamiento, jornada):
    return pd.Series(0, jornada.index)


def test_predice_solo_las_filas_que_cuentan():
    predichas = validar(LIGA, cero, 2021)
    assert predichas.index.tolist() == [2, 4, 6, 7]
    assert predichas["puntos"].tolist() == [3, 5, 0, -1]


def test_no_mide_las_jornadas_posteriores_al_corte():
    # La 4 ya tiene partidos jugados, como los adelantados.
    assert validar(LIGA, cero, 2021, hasta=3).index.tolist() == [2, 4]


def test_entrena_con_todas_las_jornadas_anteriores_y_ninguna_mas():
    vistas = []

    def espia(entrenamiento, jornada):
        vistas.append(entrenamiento.index.tolist())
        return cero(entrenamiento, jornada)

    validar(LIGA, espia, 2021)
    assert vistas == [[0, 1], [0, 1, 2, 3], [0, 1, 2, 3, 4, 5]]


def test_el_modelo_no_recibe_el_resultado():
    def espia(entrenamiento, jornada):
        assert list(jornada.columns) == VARIABLES
        return cero(entrenamiento, jornada)

    validar(LIGA, espia, 2021)


def test_falla_si_falta_una_prediccion():
    with pytest.raises(ValueError, match="jornada 2 de 2021: 1 jugadores sin predicción"):
        validar(LIGA, lambda _, jornada: pd.Series(NADA, jornada.index), 2021)


def test_falla_si_no_hay_datos_de_la_temporada():
    with pytest.raises(ValueError, match="No hay datos de 2019"):
        validar(LIGA, cero, 2019)


def test_referencia():
    assert validar(LIGA, referencia, 2021)["prediccion"].tolist() == pytest.approx([2.4] * 4)


def predicciones(jornada, puntos, prediccion):
    return pd.DataFrame(
        {"temporada": 2021, "jornada": jornada, "puntos": puntos, "prediccion": prediccion}
    )


def test_error_en_puntos():
    medidas = medir(predicciones(1, [0, 0, 10, 2], [0, 1, 7, 2]))
    assert medidas["RMSE"] == pytest.approx(2.5**0.5)
    assert medidas["MAE"] == 1


def test_el_top_es_la_media_de_las_jornadas():
    puntos = list(range(20))
    acierto = predicciones(1, puntos, puntos)
    # Todo al revés: sus diez mejores son justo los diez peores.
    fallo = predicciones(2, puntos, puntos[::-1])
    assert medir(acierto)["Top 10"] == 1
    assert medir(fallo)["Top 10"] == 0
    assert medir(pd.concat([acierto, fallo]))["Top 10"] == 0.5


def test_un_empate_en_el_decimo_puesto_cuenta_como_acierto():
    puntos = [9] * 9 + [5, 5, 0]
    prediccion = [9] * 9 + [0, 5, 0]  # elige al otro de los dos empatados
    assert medir(predicciones(1, puntos, prediccion))["Top 10"] == 1


def test_los_empates_en_la_prediccion_no_dependen_del_orden_de_las_filas():
    # Diez de veinte aciertan: predecir lo mismo para todos vale la mitad, vayan como vayan.
    puntos = [9] * 10 + [0] * 10
    assert medir(predicciones(1, puntos, [1] * 20))["Top 10"] == 0.5
    # Cinco elegidos sin duda, que aciertan, y cinco plazas para quince empatados.
    prediccion = [2] * 5 + [1] * 15
    assert medir(predicciones(1, puntos, prediccion))["Top 10"] == pytest.approx((5 + 5 / 3) / 10)
