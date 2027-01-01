import httpx
import pytest

from fantasymetrics.datos.descarga import descargar_a_archivo


def cliente(estado, peticiones, **respuesta):
    def responder(peticion):
        peticiones.append(peticion)
        return httpx.Response(estado, **respuesta)

    return httpx.Client(transport=httpx.MockTransport(responder))


def test_guarda_la_respuesta_y_no_la_vuelve_a_pedir(tmp_path):
    peticiones = []
    api = cliente(200, peticiones, content=b'{"data": {}}')
    destino = descargar_a_archivo(api, "clave-inventada", 2023, tmp_path)
    assert destino.read_bytes() == b'{"data": {}}'
    assert dict(peticiones[0].url.params) == {"fantasy": "la-liga-fantasy", "season": "2023"}
    assert peticiones[0].headers["X-AF-Api-Key"] == "clave-inventada"

    with pytest.raises(FileExistsError):
        descargar_a_archivo(api, "clave-inventada", 2023, tmp_path)
    assert len(peticiones) == 1


@pytest.mark.parametrize("estado", [302, 401, 403, 429, 500])
def test_ante_un_error_para_sin_reintentar_ni_mostrar_la_clave(tmp_path, estado):
    peticiones = []
    api = cliente(estado, peticiones, headers={"Location": "https://otra.example"})
    with pytest.raises(httpx.HTTPStatusError) as error:
        descargar_a_archivo(api, "clave-inventada", 2023, tmp_path)
    assert len(peticiones) == 1
    assert "clave-inventada" not in str(error.value)
    assert list(tmp_path.iterdir()) == []
