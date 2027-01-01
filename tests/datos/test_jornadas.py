from datetime import date

import pytest

from fantasymetrics.datos.jornadas import cerradas

LUNES, MARTES, MIERCOLES, JUEVES = (date(2020, 10, dia) for dia in (5, 6, 7, 8))


@pytest.fixture
def jornada(conexion):
    """Función que guarda la jornada 3 de unos equipos, con 11 jugadores y un entrenador."""
    conexion.execute("insert into temporadas values (2020, now(), now())")
    conexion.execute("insert into equipos select e, 'Equipo ' || e from generate_series(1, 20) e")
    conexion.execute(
        "insert into jugadores (temporada, fantasy_id, nombre, posicion, equipo_id, activo) "
        "select 2020, e * 100 + n, 'Jugador', case n when 12 then 5 else 2 end, e, true "
        "from generate_series(1, 20) e, generate_series(1, 13) n"
    )

    def guardar(equipos, dia, numeros=(1, 12)):
        conexion.execute(
            "insert into actuaciones (temporada, fantasy_id, jornada, puntos, guardada) "
            "select 2020, e * 100 + n, 3, 1, %s::date + time '06:20' at time zone 'UTC' "
            "from generate_series(%s::int, %s::int) e, generate_series(%s::int, %s::int) n",
            [dia, *equipos, *numeros],
        )

    return guardar


def test_se_cierra_en_cuanto_han_jugado_los_20(conexion, jornada):
    jornada((1, 19), LUNES)
    assert cerradas(conexion, 2020, LUNES) == []
    jornada((20, 20), MARTES)
    assert cerradas(conexion, 2020, MARTES) == [3]


def test_con_un_aplazado_se_cierra_a_los_dos_dias_del_ultimo_equipo(conexion, jornada):
    jornada((1, 10), LUNES)
    jornada((11, 18), MARTES)
    assert cerradas(conexion, 2020, MIERCOLES) == []
    # El jueves la tarea puede lanzarse unos minutos antes que el martes.
    assert cerradas(conexion, 2020, JUEVES) == [3]


def test_un_jugador_que_entra_tarde_no_retrasa_el_cierre(conexion, jornada):
    jornada((1, 18), LUNES)
    jornada((1, 1), MIERCOLES, numeros=(13, 13))
    assert cerradas(conexion, 2020, MIERCOLES) == [3]


def test_unos_partidos_adelantados_no_cierran_la_jornada(conexion, jornada):
    jornada((1, 9), LUNES)
    assert cerradas(conexion, 2020, date(2020, 12, 1)) == []


def test_un_equipo_con_10_jugadores_y_el_entrenador_no_ha_jugado(conexion, jornada):
    jornada((1, 19), LUNES)
    jornada((20, 20), LUNES, numeros=(2, 12))
    assert cerradas(conexion, 2020, LUNES) == []
