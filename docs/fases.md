# Fases de fantasyMetrics

Estado: **aprobado el 31/12/2026**.

Cada fase acaba en algo que se puede ejecutar y revisar, y no empieza hasta que se aprueba la anterior. Qué debe cumplir la aplicación está en [requisitos.md](requisitos.md), y las condiciones de los datos, en [reglas-api.md](reglas-api.md).

## Alcance de la primera versión

| Entra | No entra |
|---|---|
| Puntos y desglose desde 2023/24, en una base privada | Precios, lesiones y sanciones |
| Actualización automática de los datos | Otras fuentes en lo que se publica |
| Probabilidad de jugar y puntos esperados en la próxima jornada | Probabilidad de 10 puntos o más |
| API con las predicciones | Puntos reales, aciertos o jornadas pasadas |
| Web para móvil con los mejores jugadores | Página de cada jugador, cuentas, pagos y publicidad |

**Lo imprescindible es llegar a la fase 6.** La web puede cambiar de tecnología sin tocar lo demás.

## Fase 0. Documentación

- [x] Reglas de la API
- [x] Requisitos aprobados
- [x] Alcance y fases aprobados
- [x] Ver una respuesta real de la API y anotar qué campos trae
- [x] Diagrama de clases, en `clases.xml`
- [x] Diagrama de flujo, en `flujo.xml`

La respuesta se mira antes de dibujar las clases para no inventar sus campos. Es una sola descarga, sin código.

**Terminada cuando:** los cinco documentos están aprobados y en `main`.

## Fase 1. Base del proyecto

- [x] Proyecto de Python con `uv`, `ruff` y `pytest`
- [x] `.gitignore` y `.env.example`, antes que cualquier otro código
- [x] Comprobaciones automáticas en GitHub Actions
- [x] README, licencia y guía de trabajo

**Terminada cuando:** las comprobaciones salen en verde en GitHub.

## Fase 2. Datos en Supabase

- [x] Proyecto de Supabase y esquema SQL con migraciones numeradas
- [x] Descarga de una temporada con la key
- [x] Lectura y comprobación de la respuesta
- [x] Carga de 2023/24, 2024/25, 2025/26 y lo jugado de 2026/27
- [x] Controles de calidad

**Terminada cuando:** las cuatro temporadas pasan los controles y repetir la carga no duplica nada.

Pasan sin errores, con avisos en 2024/25 y 2025/26: a la fuente le faltan jugadores. Está medido en [reglas-api.md](reglas-api.md).

## Fase 3. Actualización automática

- [x] Tarea programada en GitHub Actions que descarga la temporada actual **una vez al día**
- [x] Guardar solo lo nuevo o lo corregido, y no hacer nada si no hay cambios
- [x] Detectar cuándo se cierra una jornada, con la regla de los requisitos
- [x] Aviso cuando falle

**Por qué cada día y no los martes o miércoles:** la temporada entera llega en una petición, así que comprobarla a diario cuesta 1 de las 60 permitidas por hora. Así no hace falta conocer el calendario:

| Caso | Qué pasa |
|---|---|
| Jornada intersemanal | Entra al día siguiente |
| Partido adelantado | Se guarda en su jornada original, aunque sea muy posterior |
| Partido aplazado | Sus puntos entran cuando se juegue. No bloquea la predicción de la jornada siguiente |
| Corrección de puntos | Sustituye al valor anterior |

**Terminada cuando:** una jornada completa entra sola, sin intervención manual.

## Fase 4. Modelos

- [x] Exploración de los datos en un cuaderno, publicado sin tablas de la fuente
- [x] Decidir cómo tratar los huecos de las temporadas pasadas, sobre todo el final de 2024/25
- [x] Variables, con un test que demuestra que ninguna usa datos futuros
- [x] Referencia: media de los últimos 5 partidos jugados × frecuencia con que juega
- [x] Modelo de probabilidad de jugar y modelo de puntos si juega
- [x] Elección con 2025/26
- [x] Prueba final con las jornadas 2 a 17 de 2026/27, una sola vez
- [ ] Una jornada en vivo: predicciones guardadas antes de que empiece y comparadas al terminar

**Error de la referencia**, medido como dicen los [requisitos](requisitos.md). La frecuencia es la de las últimas 5 jornadas:

| Temporada | RMSE | MAE | Acierto en el top 10 |
|---|---|---|---|
| 2023/24 | 3,529 | 2,527 | 10,2 % |
| 2024/25 | 3,445 | 2,439 | 10,9 % |
| 2025/26 | 3,455 | 2,458 | 11,8 % |

**Error de los candidatos en 2024/25**, la temporada de desarrollo. Con ella se ajustaron, así que la comparación que vale es la de 2025/26:

| Modelo | RMSE | MAE | Acierto en el top 10 |
|---|---|---|---|
| Referencia | 3,445 | 2,439 | 10,9 % |
| Lineal | 3,259 | 2,382 | 16,5 % |
| Árboles | 3,239 | 2,362 | 14,7 % |

**Elección con 2025/26: el modelo de árboles**, por tener el menor RMSE. No se ajustó nada después de verlo:

| Modelo | RMSE | MAE | Acierto en el top 10 |
|---|---|---|---|
| Referencia | 3,455 | 2,458 | 11,8 % |
| Lineal | 3,257 | 2,393 | 10,0 % |
| **Árboles** | **3,238** | 2,372 | 11,4 % |

- Supera a la referencia en las 37 jornadas, y al lineal, en 29.
- No mejora a la referencia en el top 10: acierta en los puntos de todos, no en quién hará la mejor puntuación.
- Por jornada, su RMSE va de 2,89 a 3,70. Con ese intervalo se compara la jornada en vivo.
- **Huecos de 2024/25:** sin entrenar con sus jornadas 29 a 38, el RMSE sube de 3,238 a 3,240. Se dejan.

**Prueba final con 2026/27: superada.** Hecha el 01/01/2027, una sola vez, con 7.416 predicciones de las jornadas 2 a 17:

| Modelo | RMSE | MAE | Acierto en el top 10 |
|---|---|---|---|
| Referencia | 3,600 | 2,549 | 21,5 % |
| **Árboles** | **3,388** | 2,470 | 23,8 % |

Supera a la referencia en las 16 jornadas. Por jornada, su RMSE va de 3,07 a 3,60.

**Dos comprobaciones distintas:** que el modelo es bueno se decide con el histórico, que son decenas de jornadas. La jornada en vivo comprueba que el proceso funciona de principio a fin. Una sola jornada depende demasiado de la suerte para medir la calidad del modelo.

**Terminada cuando:** el modelo supera a la referencia en el histórico, y el error de la jornada en vivo está dentro de lo habitual en 2025/26.

## Fase 5. Predicciones automáticas

- [ ] Cuando se cierra una jornada y sus datos están guardados, se calculan las predicciones de la siguiente
- [ ] Se guardan en la base con su hora y su versión del modelo
- [ ] Comparación interna con los puntos reales

**Terminada cuando:** se completan dos jornadas seguidas sin intervención manual.

## Fase 6. API

- [ ] Comparar opciones y elegir dónde se despliega
- [ ] FastAPI de solo lectura, con un usuario de base de datos que no puede leer los puntos ni los desgloses
- [ ] Predicciones de la próxima jornada, ordenadas por puntos esperados
- [ ] Fecha de la última actualización
- [ ] Despliegue

**Terminada cuando:** la API pública responde con las predicciones de la próxima jornada y con nada más.

## Fase 7. Web

- [ ] Comparar opciones y elegir: Next.js en Vercel, Cloudflare o AWS Amplify, entre otras
- [ ] Predicciones y mejores jugadores, pensado para móvil
- [ ] Enlace a Analítica Fantasy, hora de actualización y avisos

**Terminada cuando:** se puede usar desde el móvil y cumple los requisitos RF-12 a RF-16.

## Forma de trabajar

- **Claude** escribe código, tests y documentos, y propone los commits. **El autor** planea, decide, revisa y hace todo lo de git.
- **`main` siempre funciona** y es la única rama permanente.
- Cada bloque de trabajo, como una fase o una parte grande de ella, va en una rama que sale de `main`, como `feat/datos-temporadas`, y vuelve con las comprobaciones en verde.
- Varios commits atómicos por rama: cada uno es un cambio completo y deja los tests en verde.
- Las versiones son etiquetas sobre `main`, no una rama:

| Versión | Al terminar |
|---|---|
| `v0.1.0` | Fase 3: datos que se actualizan solos |
| `v0.2.0` | Fase 5: predicciones automáticas |
| `v0.3.0` | Fase 6: API pública |
| `v1.0.0` | Fase 7: web |

## Más adelante

- Página de cada jugador y probabilidad de 10 puntos o más.
- Mejor once de la jornada y recomendaciones para una plantilla concreta.
- Cuotas de football-data, si mejoran el modelo y autorizan su uso en la web.
