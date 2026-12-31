# fantasyMetrics

[![CI](https://github.com/pepecabrera/fantasyMetrics/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/pepecabrera/fantasyMetrics/actions/workflows/ci.yml)

Predicción de los puntos de LaLiga Fantasy de cada jugador en la próxima jornada, con Machine Learning.

**Estado:** en desarrollo. Hay datos de cuatro temporadas en una base privada, pero todavía no hay predicciones.

- [Requisitos](docs/requisitos.md): qué debe hacer y cómo se comprueba
- [Fases](docs/fases.md): qué está hecho y qué falta
- [Reglas de la API](docs/reglas-api.md): qué permite la fuente y cómo se leen sus datos
- [Diagrama de flujo](docs/flujo.xml) y [de clases](docs/clases.xml): se abren con [draw.io](https://app.diagrams.net)
- [Guía de trabajo](CONTRIBUTING.md): ramas, commits y comprobaciones

## Empezar

Necesitas [uv](https://docs.astral.sh/uv/), que instala Python y las dependencias.

```bash
uv sync
```

## Cargar los datos

Copia `.env.example` como `.env` y rellénalo. Necesitas una key propia de Analítica Fantasy y una base Postgres.

```bash
uv run --env-file .env python -m fantasymetrics.migrar          # crea las tablas que falten
uv run --env-file .env python -m fantasymetrics.descarga 2023   # una petición por temporada
uv run --env-file .env python -m fantasymetrics.carga 2023      # admite varias temporadas
uv run --env-file .env python -m fantasymetrics.controles       # solo lee y muestra recuentos
```

La temporada se nombra por su año de inicio. Las descargas se guardan en `~/fantasyMetrics-datos`, fuera del repositorio. Repetir la carga no cambia nada, y si algo no cuadra no entra ningún dato.

## Comprobaciones

```bash
uv run ruff check --fix     # errores de estilo
uv run ruff format          # formato
uv run pytest               # tests
```

GitHub ejecuta las mismas comprobaciones en cada *push*, en cualquier rama.

Los tests de base de datos se saltan si no defines `TEST_DATABASE_URL`. En GitHub se ejecutan siempre.

## Datos

Los puntos proceden de [Analítica Fantasy](https://www.analiticafantasy.com), con su autorización para este proyecto personal y gratuito. No se publican aquí: el repositorio solo contiene código, y los tests usan ejemplos inventados.

## Aviso

Proyecto personal, sin ánimo de lucro y no oficial. No está afiliado a LALIGA.

## Licencia

El código tiene licencia [MIT](LICENSE). La licencia no cubre los datos de las fuentes.
