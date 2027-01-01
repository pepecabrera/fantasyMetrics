import pytest
from conftest import en_bytes

from fantasymetrics.datos.lectura import leer


def test_lee_cada_jornada_por_su_numero_y_distingue_cero_de_no_jugar(respuesta):
    t = leer(en_bytes(respuesta), 2020)
    leido = {(a["fantasy_id"], a["jornada"]): (a["puntos"], a["minutos"]) for a in t.actuaciones}
    assert leido == {
        (1, 1): (6, 90),
        (1, 2): (0, 12),
        (2, 2): (-1, None),
        (2, 7): (3, 45),
        (3, 1): (2, None),
        (3, 7): (5, None),
    }
    assert [j["jugador_id"] for j in t.jugadores] == [101, None, 103, 104]
    assert len(t.equipos) == 2


def cambiar(respuesta, cambio):
    producto = respuesta["data"]["products"][0]
    cambio(producto, producto["players"])


@pytest.mark.parametrize(
    ("cambio", "mensaje"),
    [
        (lambda p, js: p.update(season=2021), "Se esperaba la temporada 2020"),
        (lambda p, js: p.update(rounds=[1, 2, 2]), "jornadas: 1 valores repetidos"),
        (lambda p, js: js.clear(), "ningún jugador"),
        (lambda p, js: js.append(js[0]), "fantasyPlayerId: 1 valores repetidos"),
        (lambda p, js: js[0].update(playerId=103), "playerId: 1 valores repetidos"),
        (lambda p, js: js[0].pop("isActive"), "falta el campo 'isActive'"),
        (lambda p, js: js[0]["points"].pop(), "no son uno por jornada"),
        (lambda p, js: js[0]["points"].__setitem__(0, 7), "el desglose no suma"),
        (lambda p, js: js[0]["points"].__setitem__(0, None), "tiene desglose y no tiene puntos"),
        (lambda p, js: js[0].pop("breakdown"), "tiene puntos y no tiene desglose"),
        (lambda p, js: js[0].update(totalPoints=99), "no suman totalPoints"),
    ],
)
def test_falla_si_algo_no_cuadra_sin_decir_el_nombre(respuesta, cambio, mensaje):
    cambiar(respuesta, cambio)
    with pytest.raises(ValueError, match=mensaje) as error:
        leer(en_bytes(respuesta), 2020)
    assert "Jugador" not in str(error.value)
