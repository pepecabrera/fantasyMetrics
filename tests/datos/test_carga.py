import copy

import pytest
from conftest import desglose, en_bytes

from fantasymetrics.datos.carga import guardar
from fantasymetrics.datos.lectura import leer

TABLAS = ("temporadas", "equipos", "jugadores", "actuaciones")


def cargar(conexion, respuesta):
    return guardar(conexion, leer(en_bytes(respuesta), 2020))


def contenido(conexion):
    # ctid es la posición física de la fila: cambia si se reescribe aunque quede igual.
    return {t: conexion.execute(f"select ctid, * from {t}").fetchall() for t in TABLAS[1:]}


def corregir(respuesta):
    """Descarga posterior en la que el jugador 1 pasa de 6 a 8 puntos en la jornada 1."""
    nueva = copy.deepcopy(respuesta)
    nueva["data"]["generatedAt"] = "2020-10-06T10:00:00+00:00"
    j = nueva["data"]["products"][0]["players"][0]
    j["points"][0], j["breakdown"][0], j["totalPoints"] = 8, desglose(8, 90), 8
    return nueva


def test_repetir_la_carga_no_toca_ninguna_fila(conexion, respuesta):
    assert cargar(conexion, respuesta) == (6, 0)
    antes = contenido(conexion)
    assert cargar(conexion, respuesta) == (0, 0)
    assert contenido(conexion) == antes


def test_una_correccion_sustituye_al_valor_y_queda_marcada(conexion, respuesta):
    cargar(conexion, respuesta)
    assert cargar(conexion, corregir(respuesta)) == (0, 1)
    corregidas = conexion.execute(
        "select fantasy_id, jornada, puntos from actuaciones where corregida is not null"
    ).fetchall()
    assert corregidas == [(1, 1, 8)]


def test_un_jugador_que_cambia_de_equipo_se_actualiza(conexion, respuesta):
    cargar(conexion, respuesta)
    respuesta["data"]["products"][0]["players"][0].update(teamId=50, teamName="Equipo 0")
    cargar(conexion, respuesta)
    consulta = "select equipo_id from jugadores where fantasy_id = 1"
    assert conexion.execute(consulta).fetchone() == (50,)


def test_un_archivo_viejo_no_pisa_datos_mas_nuevos(conexion, respuesta):
    cargar(conexion, corregir(respuesta))
    antes = contenido(conexion)
    with pytest.raises(ValueError, match="más nueva"):
        cargar(conexion, respuesta)
    assert contenido(conexion) == antes


def test_si_desaparecen_puntos_guardados_no_entra_nada(conexion, respuesta):
    cargar(conexion, respuesta)
    antes = contenido(conexion)
    incompleta = corregir(respuesta)
    j = incompleta["data"]["products"][0]["players"][1]
    j["points"][1], j["breakdown"][1], j["totalPoints"] = None, None, 3
    with pytest.raises(ValueError, match="faltan 1 actuaciones"):
        cargar(conexion, incompleta)
    assert contenido(conexion) == antes
