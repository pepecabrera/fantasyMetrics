from datetime import UTC, datetime, timedelta

import pytest

from fantasymetrics.modelos.predicciones import VERSION, guardar

MANANA = datetime.now(UTC) + timedelta(days=1)


@pytest.fixture
def liga(conexion):
    """Tres jornadas jugadas por 20 equipos. De cada uno, fantasy_id = equipo * 100 + n.

    Del 1 al 11 juegan siempre; el 12, solo la primera; el 13 es el entrenador; el 14 ya no está
    activo, y el 15 no ha jugado nunca.
    """
    conexion.execute("insert into temporadas values (2020, now(), now())")
    conexion.execute("insert into equipos select e, 'Equipo ' || e from generate_series(1, 20) e")
    conexion.execute(
        "insert into jugadores (temporada, fantasy_id, nombre, posicion, equipo_id, activo) "
        "select 2020, e * 100 + n, 'Jugador', case n when 13 then 5 else 1 + n % 4 end, e, n <> 14 "
        "from generate_series(1, 20) e, generate_series(1, 15) n"
    )
    for jornada in (1, 2, 3):
        jugar(conexion, jornada, (1, 20))


def jugar(conexion, jornada, equipos):
    conexion.execute(
        "insert into actuaciones (temporada, fantasy_id, jornada, puntos, minutos) "
        "select 2020, e * 100 + n, %(j)s, n %% 7, case when n = 13 then null "
        "when n = 12 and %(j)s > 1 then null else 90 end "
        "from generate_series(%(de)s::int, %(a)s::int) e, generate_series(1, 14) n",
        {"j": jornada, "de": equipos[0], "a": equipos[1]},
    )


def guardadas(conexion):
    return conexion.execute("select * from predicciones order by fantasy_id").fetchall()


def test_guarda_la_proxima_jornada_de_los_activos_que_han_jugado(conexion, liga):
    assert guardar(conexion, 2020, MANANA) == (4, 240)
    numeros = conexion.execute(
        "select distinct fantasy_id % 100 from predicciones order by 1"
    ).fetchall()
    assert [n for (n,) in numeros] == list(range(1, 13))


def test_guarda_la_hora_la_version_y_los_esperados(conexion, liga):
    antes = datetime.now(UTC)
    guardar(conexion, 2020, MANANA)
    for fila in conexion.execute(
        "select version_modelo, calculada, prob_jugar, puntos_si_juega, puntos_esperados "
        "from predicciones"
    ):
        version, calculada, probabilidad, puntos, esperados = fila
        assert version == VERSION
        assert antes <= calculada <= datetime.now(UTC)
        assert esperados == pytest.approx(probabilidad * puntos)


def test_con_la_jornada_empezada_no_guarda_nada(conexion, liga):
    with pytest.raises(ValueError, match="la jornada 4 ya ha empezado"):
        guardar(conexion, 2020, datetime.now(UTC))
    assert guardadas(conexion) == []


def test_una_prediccion_guardada_no_cambia(conexion, liga):
    guardar(conexion, 2020, MANANA)
    antes = guardadas(conexion)
    conexion.execute("update actuaciones set puntos = 20")
    with pytest.raises(ValueError, match="la jornada 4 ya tiene predicciones"):
        guardar(conexion, 2020, MANANA)
    assert guardadas(conexion) == antes


def test_no_predice_un_partido_adelantado_que_ya_se_ha_jugado(conexion, liga):
    jugar(conexion, 4, (1, 2))
    assert guardar(conexion, 2020, MANANA) == (4, 216)
    assert min(fila[1] for fila in guardadas(conexion)) == 301


def test_falla_si_la_hora_no_tiene_zona(conexion, liga):
    with pytest.raises(ValueError, match="zona horaria"):
        guardar(conexion, 2020, MANANA.replace(tzinfo=None))


def test_falla_si_la_temporada_ha_terminado(conexion, liga):
    jugar(conexion, 38, (1, 20))
    with pytest.raises(ValueError, match="la temporada 2020 ya ha terminado"):
        guardar(conexion, 2020, MANANA)
