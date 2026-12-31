# fantasyMetrics

[![CI](https://github.com/pepecabrera/fantasyMetrics/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/pepecabrera/fantasyMetrics/actions/workflows/ci.yml)

Predicción de los puntos de LaLiga Fantasy de cada jugador en la próxima jornada, con Machine Learning.

**Estado:** en desarrollo. Todavía no hay datos ni predicciones.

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

## Comprobaciones

```bash
uv run ruff check --fix     # errores de estilo
uv run ruff format          # formato
uv run pytest               # tests
```

GitHub ejecuta las mismas comprobaciones en cada *push*, en cualquier rama.

## Datos

Los puntos proceden de [Analítica Fantasy](https://www.analiticafantasy.com), con su autorización para este proyecto personal y gratuito. No se publican aquí: el repositorio solo contiene código, y los tests usan ejemplos inventados.

## Aviso

Proyecto personal, sin ánimo de lucro y no oficial. No está afiliado a LALIGA.

## Licencia

El código tiene licencia [MIT](LICENSE). La licencia no cubre los datos de las fuentes.
