import json
import os

import psycopg
import pytest

from fantasymetrics.datos.migrar import migrar

# Variable distinta de DATABASE_URL para que los tests nunca toquen la base real.
URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture
def conexion():
    """Base con el esquema aplicado en un espacio propio que se deshace al terminar."""
    if not URL:
        pytest.skip("falta TEST_DATABASE_URL")
    with psycopg.connect(URL) as conexion:
        conexion.execute("create schema prueba")
        conexion.execute("set local search_path to prueba")
        assert migrar(conexion) == ["001_datos.sql", "002_predicciones.sql"]
        yield conexion
        conexion.rollback()


@pytest.fixture
def respuesta():
    """Respuesta inventada con la forma de la real: tres jornadas, la 7 adelantada."""
    return {
        "data": {
            "version": 1,
            "generatedAt": "2020-10-05T10:00:00.1234567+00:00",
            "products": [
                {
                    "season": 2020,
                    "pointsUpdatedAt": "2020-10-05T04:30:00+00:00",
                    "rounds": [1, 2, 7],
                    "players": [
                        jugador(1, 101, 4, [6, 0, None], [90, 12, None]),
                        # Suplente amonestado: resta puntos sin jugar.
                        jugador(2, None, 2, [None, -1, 3], [None, None, 45]),
                        jugador(3, 103, 5, [2, None, 5], None),
                        jugador(4, 104, 1, [None, None, None], None),
                    ],
                }
            ],
        }
    }


def jugador(id_, player_id, posicion, puntos, minutos):
    j = {
        "fantasyPlayerId": id_,
        "name": f"Jugador {id_}",
        "positionId": posicion,
        "teamId": 50 + id_ % 2,
        "teamName": f"Equipo {id_ % 2}",
        "isActive": True,
        "points": puntos,
    }
    if player_id:
        j["playerId"] = player_id
    if any(p is not None for p in puntos):
        j["totalPoints"] = sum(p for p in puntos if p is not None)
        j["breakdown"] = [None] * len(puntos)
    if minutos:
        j["breakdown"] = [desglose(p, m) for p, m in zip(puntos, minutos, strict=True)]
    return j


def desglose(puntos, minutos):
    if puntos is None:
        return None
    if minutos is None:
        return {"yellowCards": [1, puntos]}
    return {"minutes": [minutos, 1], "marca": [None, puntos - 1]}


def en_bytes(respuesta):
    return json.dumps(respuesta).encode()
