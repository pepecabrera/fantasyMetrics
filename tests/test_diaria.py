from datetime import date

import httpx
import pytest
from conftest import en_bytes

from fantasymetrics.diaria import actualizar

HOY = date(2020, 10, 5)


def api(pedidas, estado=200, contenido=b""):
    def responder(peticion):
        pedidas.append(peticion.url.params["season"])
        return httpx.Response(estado, content=contenido)

    return httpx.Client(transport=httpx.MockTransport(responder))


def test_guarda_la_temporada_actual_y_al_dia_siguiente_no_hay_nada_nuevo(conexion, respuesta):
    pedidas = []
    with api(pedidas, contenido=en_bytes(respuesta)) as cliente:
        primera = actualizar(cliente, "clave-inventada", conexion, HOY)
        segunda = actualizar(cliente, "clave-inventada", conexion, date(2021, 2, 1))
    assert primera == ["2020: 6 actuaciones nuevas y 0 corregidas", "Jornadas cerradas: ninguna"]
    assert segunda[0] == "2020: 0 actuaciones nuevas y 0 corregidas"
    assert pedidas == ["2020", "2020"]


@pytest.mark.parametrize("estado", [401, 403, 429, 500])
def test_si_la_api_falla_no_reintenta_ni_guarda(conexion, estado):
    pedidas = []
    with api(pedidas, estado) as cliente, pytest.raises(httpx.HTTPStatusError):
        actualizar(cliente, "clave-inventada", conexion, HOY)
    assert len(pedidas) == 1
    assert conexion.execute("select count(*) from temporadas").fetchone() == (0,)
