import random

import pandas as pd
import pytest

from fantasymetrics.modelos.variables import VARIABLES, calcular, leer


def jugador(fantasy_id=1, jugador_id=101, temporada=2020, equipo=1, posicion=4):
    return {
        "temporada": temporada,
        "fantasy_id": fantasy_id,
        "jugador_id": jugador_id,
        "posicion": posicion,
        "equipo_id": equipo,
    }


def actuacion(jornada, puntos=5, minutos=90, fantasy_id=1, temporada=2020):
    return {
        "temporada": temporada,
        "fantasy_id": fantasy_id,
        "jornada": jornada,
        "puntos": puntos,
        "minutos": minutos,
    }


def variables(actuaciones, jugadores=None, jornadas=range(1, 39)):
    """Filas del jugador 1, por temporada y jornada. Su equipo juega esas jornadas de 2020."""
    otros = range(900, 911)
    tabla = calcular(
        pd.DataFrame([*(jugadores or [jugador()]), *(jugador(n, n) for n in otros)]),
        pd.DataFrame(
            [*actuaciones, *(actuacion(j, fantasy_id=n) for j in jornadas for n in otros)]
        ),
    )
    return tabla[tabla.fantasy_id == 1].set_index(["temporada", "jornada"])


@pytest.fixture(scope="module")
def liga():
    """Dos temporadas de dos equipos de 14, con datos al azar. El último no tiene jugador_id."""
    azar = random.Random(0)
    jugadores, actuaciones = [], []
    for temporada in (2020, 2021):
        for n in range(28):
            # fantasy_id cambia de una temporada a otra; jugador_id, no.
            id_ = n + 100 * (temporada - 2020)
            persona = None if n == 27 else 1000 + n
            jugadores.append(jugador(id_, persona, temporada, n // 14, 1 + n % 4))
            for jornada in range(1, 39):
                if azar.random() < 0.9:
                    minutos = azar.choice([None, *range(1, 91)])
                    puntos = azar.randrange(-2, 15)
                    actuaciones.append(actuacion(jornada, puntos, minutos, id_, temporada))
    return pd.DataFrame(jugadores), pd.DataFrame(actuaciones)


def test_ninguna_variable_usa_la_propia_jornada_ni_las_siguientes(liga):
    jugadores, actuaciones = liga
    original = calcular(jugadores, actuaciones)
    # Que no pase por estar todo vacío: en la última jornada no falta ninguna variable.
    assert original.loc[original.jornada == 38, VARIABLES].notna().all(axis=None)

    todas = original[["temporada", "fantasy_id", "jornada"]]
    for temporada in (2020, 2021):
        for jornada in range(1, 39):
            posteriores = (actuaciones.temporada > temporada) | (
                (actuaciones.temporada == temporada) & (actuaciones.jornada >= jornada)
            )
            pasado = actuaciones[~posteriores]
            # Otro futuro: juegan todos, también quienes no estaban, y con otros puntos.
            otro = todas[
                (todas.temporada > temporada)
                | ((todas.temporada == temporada) & (todas.jornada >= jornada))
            ].assign(puntos=50, minutos=1)

            filas = (original.temporada == temporada) & (original.jornada == jornada)
            # Sin futuro es lo que pasa al predecir: la jornada aún no se ha jugado.
            for falsas in (pasado, pd.concat([pasado, otro])):
                pd.testing.assert_frame_equal(
                    calcular(jugadores, falsas).loc[filas, VARIABLES],
                    original.loc[filas, VARIABLES],
                )


def test_los_puntos_son_de_partidos_jugados_y_la_participacion_de_todos():
    fila = variables(
        [
            actuacion(1, 10, 90),
            actuacion(2, 4, 30),
            actuacion(3, -1, None),  # suplente amonestado: puntúa sin jugar
            actuacion(5, 1, 60),
            actuacion(6, 20, 90),
        ]
    ).loc[(2020, 6)]
    assert fila[["puntos_5", "puntos_10", "puntos_20"]].tolist() == [5, 5, 5]
    assert (fila.minutos_jugados_10, fila.partidos) == (60, 3)
    assert (fila.jugado_5, fila.minutos_5, fila.ausencia) == (0.6, 36, 1)


def test_cada_media_usa_sus_ultimos_partidos():
    fila = variables([actuacion(j, puntos=j) for j in range(1, 31)]).loc[(2020, 31)]
    assert fila[["puntos_5", "puntos_10", "puntos_20"]].tolist() == [28, 25.5, 20.5]


def test_sin_historial_es_nulo_y_no_cero():
    fila = variables([actuacion(1)]).loc[(2020, 1)]
    assert set(fila[VARIABLES].dropna().index) == {"posicion"}


def test_si_su_equipo_no_ha_jugado_no_se_sabe_si_jugo():
    # La 3 está aplazada: ni es una ausencia ni entra en las medias.
    tabla = variables([actuacion(1), actuacion(2)], jornadas=[1, 2, 4])
    assert tabla.jugo[2020].loc[[2, 4]].tolist() == [1, 0]
    assert pd.isna(tabla.jugo[(2020, 3)])
    assert tabla.jugado_5[(2020, 4)] == 1
    assert tabla.ausencia[(2020, 4)] == 2


def test_une_temporadas_solo_con_jugador_id():
    def segunda(jugador_id):
        # Con el mismo fantasy_id en las dos: no basta para unirlas.
        jugadores = [jugador(1, jugador_id), jugador(1, jugador_id, temporada=2021)]
        return variables([actuacion(38, puntos=7)], jugadores).loc[(2021, 1)]

    assert (segunda(101).puntos_5, segunda(101).ausencia) == (7, 1)
    assert pd.isna(segunda(None).puntos_5)


def test_lee_hasta_la_temporada_pedida_y_sin_entrenadores(conexion):
    conexion.execute("insert into equipos values (1, 'A')")
    for temporada in (2020, 2021):
        conexion.execute("insert into temporadas values (%s, now(), now())", [temporada])
        conexion.execute(
            "insert into jugadores values (%(t)s, 1, 101, 'J', 4, 1, true), "
            "(%(t)s, 2, null, 'E', 5, 1, true)",
            {"t": temporada},
        )
        conexion.execute(
            "insert into actuaciones (temporada, fantasy_id, jornada, puntos, minutos) "
            "values (%(t)s, 1, 3, 6, 90), (%(t)s, 2, 3, 2, null)",
            {"t": temporada},
        )
    jugadores, actuaciones = leer(conexion, hasta=2020)
    assert jugadores.values.tolist() == [[2020, 1, 101, 4, 1]]
    assert actuaciones.values.tolist() == [[2020, 1, 3, 6, 90]]
    tabla = calcular(jugadores, actuaciones)
    assert tabla.loc[tabla.jugo == 1, ["jornada", "puntos"]].values.tolist() == [[3, 6]]
