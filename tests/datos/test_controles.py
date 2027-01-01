from datetime import date

import pytest

from fantasymetrics.datos.controles import controlar, temporada_de


@pytest.mark.parametrize(
    ("dia", "temporada"), [(date(2021, 6, 30), 2020), (date(2021, 7, 1), 2021)]
)
def test_la_temporada_cambia_en_julio(dia, temporada):
    assert temporada_de(dia) == temporada


@pytest.fixture
def temporada_entera(conexion):
    """20 equipos con 11 jugadores y un entrenador, y 38 jornadas."""
    conexion.execute("insert into temporadas values (2020, now(), now())")
    conexion.execute("insert into equipos select e, 'Equipo ' || e from generate_series(1, 20) e")
    conexion.execute(
        "insert into jugadores (temporada, fantasy_id, nombre, posicion, equipo_id, activo) "
        "select 2020, e * 100 + n, 'Jugador', case n when 12 then 5 else 2 end, e, true "
        "from generate_series(1, 20) e, generate_series(1, 12) n"
    )
    conexion.execute(
        "insert into actuaciones (temporada, fantasy_id, jornada, puntos, minutos, desglose) "
        "select 2020, fantasy_id, jornada, 1, case posicion when 5 then null else 90 end, "
        """case posicion when 5 then null else '{"minutes": [90, 1]}'::jsonb end """
        "from jugadores, generate_series(1, 38) jornada"
    )
    return conexion


TERMINADA, EN_JUEGO = date(2021, 8, 1), date(2021, 5, 1)


def test_una_temporada_entera_no_tiene_problemas(temporada_entera):
    assert controlar(temporada_entera, TERMINADA) == (
        [
            "2020: 240 jugadores, 9120 actuaciones, 38 jornadas completas, 100.0 % de los minutos",
        ],
        [],
        [],
    )


def test_un_equipo_con_menos_de_11_es_un_aviso_si_la_temporada_ha_terminado(temporada_entera):
    # Quedan 10 jugadores y el entrenador, que no cuenta.
    temporada_entera.execute("delete from actuaciones where fantasy_id = 101 and jornada = 9")
    lineas, avisos, errores = controlar(temporada_entera, TERMINADA)
    assert "37 jornadas completas" in lineas[0]
    assert avisos == ["2020: 1 veces un equipo tiene menos de 11 jugadores"]
    assert errores == []
    assert controlar(temporada_entera, EN_JUEGO)[1:] == ([], [])


def test_un_equipo_sin_jugadores_es_un_error_si_la_temporada_ha_terminado(temporada_entera):
    temporada_entera.execute(
        "delete from actuaciones where fantasy_id between 101 and 111 and jornada = 9"
    )
    assert controlar(temporada_entera, TERMINADA)[2] == ["2020: 1 jornadas sin los 20 equipos"]
    assert controlar(temporada_entera, EN_JUEGO)[2] == []


def test_una_temporada_terminada_sin_actuaciones_es_un_error(temporada_entera):
    temporada_entera.execute("delete from actuaciones")
    assert controlar(temporada_entera, TERMINADA)[2] == ["2020: 38 jornadas sin los 20 equipos"]


def test_un_desglose_que_no_suma_es_un_error(temporada_entera):
    temporada_entera.execute(
        "update actuaciones set puntos = 5 where fantasy_id = 101 and jornada = 9"
    )
    errores = ["2020: 1 desgloses que no suman los puntos"]
    assert controlar(temporada_entera, EN_JUEGO)[2] == errores
