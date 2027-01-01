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
uv run --env-file .env python -m fantasymetrics.datos.migrar          # crea las tablas que falten
uv run --env-file .env python -m fantasymetrics.datos.descarga 2023   # una petición por temporada
uv run --env-file .env python -m fantasymetrics.datos.carga 2023      # admite varias temporadas
uv run --env-file .env python -m fantasymetrics.datos.controles       # solo lee y muestra recuentos
```

La temporada se nombra por su año de inicio. Las descargas se guardan en `~/fantasyMetrics-datos`, fuera del repositorio. Repetir la carga no cambia nada, y si algo no cuadra no entra ningún dato.

## Tarea diaria

GitHub Actions la lanza todos los días a las 06:17 UTC. Descarga la temporada actual, guarda lo nuevo y lo corregido, y dice qué jornadas se han cerrado. Necesita los secretos `AF_API_KEY` y `DATABASE_URL` en *Settings → Secrets and variables → Actions*.

Si algo falla o no cuadra, no guarda nada ni reintenta, y GitHub avisa por correo. GitHub desactiva las tareas programadas tras 60 días sin actividad en el repositorio: se reactivan en la pestaña *Actions*.

También se puede lanzar a mano, en la pestaña *Actions* con *Run workflow*, o en local:

```bash
uv run --env-file .env python -m fantasymetrics.diaria
```

## Predecir la próxima jornada

Entrena el modelo con todo lo anterior y guarda las predicciones. Hay que indicar cuándo empieza la jornada, con su zona horaria, porque la fuente no da fechas:

```bash
uv run --env-file .env python -m fantasymetrics.modelos.predicciones 2020-09-12T14:00+02:00
```

Si la jornada ya ha empezado o ya tiene predicciones, no guarda nada.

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
