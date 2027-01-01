"""Descarga una temporada de Analítica Fantasy y la guarda fuera del repositorio.

Para lanzarla: uv run --env-file .env python -m fantasymetrics.datos.descarga 2023
"""

import os
import sys
from pathlib import Path

import httpx

URL = "https://server.analiticafantasy.com/api/v1/partner/players/season"
CARPETA = Path.home() / "fantasyMetrics-datos"


def descargar(cliente: httpx.Client, clave: str, temporada: int) -> bytes:
    """Hace una sola petición. Ante cualquier error falla, sin reintentar."""
    respuesta = cliente.get(
        URL,
        params={"fantasy": "la-liga-fantasy", "season": temporada},
        headers={"X-AF-Api-Key": clave},
        # Una redirección llevaría la key a otra dirección.
        follow_redirects=False,
    )
    respuesta.raise_for_status()
    return respuesta.content


def descargar_a_archivo(
    cliente: httpx.Client, clave: str, temporada: int, carpeta: Path = CARPETA
) -> Path:
    """Guarda la respuesta tal cual. Si el archivo ya existe, falla sin pedir nada."""
    destino = carpeta / f"temporada-{temporada}.json"
    if destino.exists():
        raise FileExistsError(f"{destino} ya existe: cada temporada se descarga una sola vez")
    contenido = descargar(cliente, clave, temporada)
    carpeta.mkdir(exist_ok=True)
    destino.write_bytes(contenido)
    return destino


if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        raise SystemExit("Indica el año de inicio de la temporada, por ejemplo 2023")
    clave = os.environ.get("AF_API_KEY")
    if not clave:
        raise SystemExit("Falta AF_API_KEY. Rellena .env y usa: uv run --env-file .env ...")
    with httpx.Client(timeout=60) as cliente:
        try:
            destino = descargar_a_archivo(cliente, clave, int(sys.argv[1]))
        except (httpx.HTTPError, FileExistsError) as error:
            raise SystemExit(f"No se ha descargado: {error}") from None
    print(f"Guardada en {destino}")
