"""Lee y comprueba la respuesta de Analítica Fantasy. No toca la base de datos.

Los errores solo dicen el identificador y la jornada: los registros de las tareas son públicos.
"""

import json
from dataclasses import dataclass

ENTRENADOR = 5


@dataclass
class Temporada:
    temporada: int
    puntos_actualizados: str
    ultima_descarga: str
    equipos: list[dict]
    jugadores: list[dict]
    actuaciones: list[dict]


def leer(contenido: bytes, temporada: int) -> Temporada:
    """Devuelve las filas de cada tabla. Falla si falta un campo o algo no cuadra."""
    try:
        return _leer(json.loads(contenido)["data"], temporada)
    except KeyError as error:
        raise ValueError(f"Temporada {temporada}: falta el campo {error}") from None


def _leer(data: dict, temporada: int) -> Temporada:
    if len(data["products"]) != 1:
        raise ValueError(f"Temporada {temporada}: se esperaba un solo producto")
    producto = data["products"][0]
    if producto["season"] != temporada:
        raise ValueError(f"Se esperaba la temporada {temporada} y llega {producto['season']}")
    jornadas = producto["rounds"]
    _sin_repetidos("jornadas", jornadas)
    if not producto["players"]:
        raise ValueError(f"Temporada {temporada}: no llega ningún jugador")

    equipos, jugadores, actuaciones = {}, [], []
    for j in producto["players"]:
        equipos[j["teamId"]] = j["teamName"]
        jugadores.append(
            {
                "fantasy_id": j["fantasyPlayerId"],
                "jugador_id": j.get("playerId"),
                "nombre": j["name"],
                "posicion": j["positionId"],
                "equipo_id": j["teamId"],
                "activo": j["isActive"],
            }
        )
        actuaciones += _actuaciones(j, jornadas)
    _sin_repetidos("fantasyPlayerId", [j["fantasy_id"] for j in jugadores])
    _sin_repetidos("playerId", [j["jugador_id"] for j in jugadores if j["jugador_id"] is not None])

    return Temporada(
        temporada=temporada,
        puntos_actualizados=producto["pointsUpdatedAt"],
        ultima_descarga=data["generatedAt"],
        equipos=[{"equipo_id": id_, "nombre": nombre} for id_, nombre in equipos.items()],
        jugadores=jugadores,
        actuaciones=actuaciones,
    )


def _actuaciones(j: dict, jornadas: list[int]) -> list[dict]:
    """Una fila por jornada con puntos."""
    quien = f"fantasyPlayerId {j['fantasyPlayerId']}"
    puntos = j["points"]
    # Quien no ha puntuado en toda la temporada no trae desglose.
    desgloses = j.get("breakdown") or [None] * len(jornadas)
    if not len(puntos) == len(desgloses) == len(jornadas):
        raise ValueError(f"{quien}: sus puntos o desgloses no son uno por jornada")

    filas = []
    for jornada, total, desglose in zip(jornadas, puntos, desgloses, strict=True):
        if total is None and desglose is None:
            continue
        if total is None:
            raise ValueError(f"{quien}, jornada {jornada}: tiene desglose y no tiene puntos")
        # Sin desglose no se sabe si jugó: guardarlo así diría que no.
        if desglose is None and j["positionId"] != ENTRENADOR:
            raise ValueError(f"{quien}, jornada {jornada}: tiene puntos y no tiene desglose")
        if desglose is not None and sum(p for _, p in desglose.values()) != total:
            raise ValueError(f"{quien}, jornada {jornada}: el desglose no suma los puntos")
        filas.append(
            {
                "fantasy_id": j["fantasyPlayerId"],
                "jornada": jornada,
                "puntos": total,
                "minutos": desglose["minutes"][0] if desglose and "minutes" in desglose else None,
                "desglose": desglose,
            }
        )
    if sum(f["puntos"] for f in filas) != j.get("totalPoints", 0):
        raise ValueError(f"{quien}: sus jornadas no suman totalPoints")
    return filas


def _sin_repetidos(campo: str, valores: list[int]) -> None:
    repetidos = len(valores) - len(set(valores))
    if repetidos:
        raise ValueError(f"{campo}: {repetidos} valores repetidos")
