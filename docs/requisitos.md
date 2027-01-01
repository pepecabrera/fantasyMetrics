# Requisitos de fantasyMetrics

Fecha: 31/12/2026. Estado: **aprobado el 31/12/2026**.

Qué debe hacer la aplicación y cómo se comprueba. El orden de trabajo está en [fases.md](fases.md).

## 1. Objetivo

Una web gratuita que predice los puntos de **LaLiga Fantasy** de cada jugador en la próxima jornada, para ayudar a decidir a quién fichar o alinear. Es un proyecto personal, sin ánimo de lucro y no oficial.

| Quién | Qué necesita |
|---|---|
| Jugador de LaLiga Fantasy | Ver desde el móvil, sin registrarse, quién puntuará más en la próxima jornada |
| Quien revise el proyecto como currículum | Entender el método y sus resultados en el repositorio |
| Autor | Practicar Machine Learning, saber cuándo falla algo y mejorar los modelos |

**Sería un fracaso:**

- Publicar un modelo que no supera a la referencia.
- Lograr un buen resultado con datos que no se conocían antes del partido.
- Incumplir las condiciones de una fuente.

## 2. Fuentes

| Fuente | Para qué | Condiciones |
|---|---|---|
| **Analítica Fantasy** | Puntos y desglose por jornada desde 2023/24. Es la única fuente del modelo que se publica | Autorizada por escrito. Están en [reglas-api.md](reglas-api.md) |
| **football-data.co.uk** | Solo pruebas privadas: medir si las cuotas mejoran el modelo | Uso privado y no comercial, con dos descargas automáticas por semana como máximo |

No se usan la API de LALIGA Fantasy, FutbolFantasy ni Biwenger: ni peticiones, ni datos.

## 3. Requisitos funcionales

### Obtener y guardar datos

| Id | Requisito | Se cumple cuando |
|---|---|---|
| RF-01 | Descargar las temporadas 2023/24 a 2025/26 | Las tres están guardadas y no se vuelven a pedir |
| RF-02 | Actualizar la temporada actual tras cada jornada | La jornada nueva entra sola, y una corrección posterior sustituye al valor anterior |
| RF-03 | Guardar los puntos, el desglose y si jugó, por jugador y jornada | «No jugó» y «jugó y sacó 0» quedan guardados de forma distinta |
| RF-04 | Reconocer a cada jugador entre temporadas | Se une por `playerId`. Quien no lo tiene se guarda, pero no se une a otro por su nombre |
| RF-05 | Controlar la calidad de los datos | Avisa de duplicados, de jornadas que faltan y de desgloses que no suman los puntos |
| RF-06 | Avisar cuando falle una tarea | El autor recibe el aviso sin tener que mirar |

### Predecir

| Id | Requisito | Se cumple cuando |
|---|---|---|
| RF-07 | Calcular una referencia: media de los últimos 5 partidos jugados × frecuencia con que juega | Se conoce su RMSE con estos datos |
| RF-08 | Predecir la probabilidad de jugar y los puntos esperados de cada jugador | El RMSE es menor que el de la referencia, en jornadas que el modelo no ha visto |
| RF-09 | Usar solo datos anteriores a la jornada que se predice | Un test lo demuestra |
| RF-10 | Calcular las predicciones de la próxima jornada cuando se cierre la anterior y sus datos estén guardados | Cada predicción lleva su hora y su versión del modelo, y no cambia después. Si la jornada ya ha empezado, no se guarda ninguna predicción nueva |
| RF-11 | Comparar cada predicción con los puntos reales | La comparación existe tras cada jornada y **solo es interna** |

### Mostrar

| Id | Requisito | Se cumple cuando |
|---|---|---|
| RF-12 | Mostrar las predicciones de la próxima jornada | Cada jugador activo tiene equipo, posición, probabilidad de jugar y puntos esperados |
| RF-13 | Mostrar los mejores jugadores | Se ordenan por puntos esperados y se filtran por posición |
| RF-14 | Indicar la hora de la última actualización | Se ve en la web, también si la última descarga falló |
| RF-15 | Citar a Analítica Fantasy con un enlace y avisar de que la web no es oficial ni está afiliada a LALIGA | Se ve en la web y en el README |
| RF-16 | Avisar de que las predicciones no tienen en cuenta lesiones ni sanciones | Se ve junto a las predicciones, mientras no haya una fuente autorizada que las dé |

## 4. Requisitos no funcionales

| Id | Requisito |
|---|---|
| RNF-01 | **Respeto a las fuentes:** se cumplen los límites del apartado 2. Ante un 401, un 403 o un 429, la tarea se detiene y no reintenta |
| RNF-02 | **Parada:** si Analítica Fantasy retira la autorización, o LALIGA pide que se pare, se pueden detener el mismo día las tareas y la web |
| RNF-03 | **Datos privados:** la base es privada, con RLS activado en todas las tablas. FastAPI devuelve solo resultados de los modelos, nunca puntos reales ni desgloses |
| RNF-04 | **Repositorio público seguro:** ni claves, ni datos descargados, ni volcados, ni tablas de las fuentes. Los tests usan ejemplos inventados |
| RNF-05 | **Sin duplicados:** repetir una carga deja la base igual |
| RNF-06 | **Sin datos inventados:** si falta un campo obligatorio, la tarea falla con un error claro. Nunca se guarda un cero en su lugar |
| RNF-07 | **Modelos por lotes:** visitar la web nunca ejecuta un modelo ni llama a una fuente |
| RNF-08 | **Web pensada para el móvil**, en español |
| RNF-09 | **Comprobaciones automáticas:** tests y linter en cada *push* |

## 5. Reglas del dominio

- La temporada se nombra por su año de inicio, como en la API: 2026 es la 2026/27.
- «Jugar» es tener al menos un minuto. Se puede puntuar sin jugar: un suplente amonestado resta puntos.
- No tener puntos solo cuenta como «no jugó» si su equipo ya ha jugado esa jornada.
- El orden de las jornadas no siempre es el orden en que se jugaron: hay partidos adelantados y aplazados.
- Los puntos de un partido adelantado o aplazado cuentan en su jornada original.
- Un partido aplazado no impide dar por cerrada su jornada ni predecir la siguiente. Uno adelantado no cambia cuál es la próxima.
- Un equipo ha jugado una jornada si al menos 11 de sus jugadores tienen puntos en ella.
- **Una jornada se cierra** cuando han jugado los 20 equipos, o cuando ha jugado al menos la mitad y pasan dos días sin que entre ninguno más.
- Los entrenadores (posición 5) no se predicen.

## 6. Validación y publicación

1. **Desarrollo** con 2023/24 y 2024/25, siempre entrenando con el pasado y prediciendo la jornada siguiente.
2. **Elección** del modelo con 2025/26.
3. **Prueba final**, una sola vez, con las jornadas 2 a 17 de 2026/27. Hasta entonces no se usan para decidir nada.
4. **Jornada en vivo:** se guardan las predicciones antes de que empiece y se comparan al terminar. Comprueba que el proceso funciona, no la calidad del modelo: una sola jornada depende demasiado de la suerte.
5. **Se publica** si el modelo supera a la referencia en la elección y en la prueba final, y la jornada en vivo sale bien.
6. El resultado se escribe en el repositorio aunque sea malo. No aparece en la web.

Con tres temporadas de histórico ya no hace falta reservar las últimas jornadas de 2026/27, y la web puede estar lista antes de que acabe la temporada.

### Cómo se mide el error

Decidido el 01/01/2027, después de [explorar los datos](../cuadernos/exploracion.ipynb) y antes de medir ningún error.

| Qué | Decisión | Motivo |
|---|---|---|
| Jugadores | Cuenta quien jugó alguna de las últimas 10 jornadas, también las de la temporada anterior | Solo usa lo que se sabía antes, y cubre el 97 % de los partidos jugados. Con todos, acertar quién no juega sería demasiado fácil |
| Jornadas | De la 2 a la 38 | En la 1, cerca del 40 % de los que juegan no cumple la regla anterior |
| Huecos de 2024/25 | No se excluyen. Se mide después cuánto cambia el resultado sin ellos | Con la regla de las 10 jornadas no se nota su efecto a simple vista |
| Sin `playerId` | Cuentan, sin unir sus temporadas | Suman entre el 13 % y el 15 % de los partidos jugados de 2023/24 y 2024/25 |
| Métrica | Decide el RMSE. El MAE y el acierto en el top 10 son de apoyo | Se predice una media. El MAE premia acertar la mediana y favorecería predecir de menos |

### Prueba final

Fijado el 01/01/2027, antes de hacerla.

| Qué | Decisión |
|---|---|
| Jornadas que se miden | De la 2 a la 17 de 2026/27: 16 jornadas, todas cerradas y con los 20 equipos |
| Jornadas que no entran | La 1, por la regla anterior, y de la 18 en adelante, aunque se cierren antes de hacer la prueba. Tampoco los partidos ya jugados de la 23, que se adelantaron |
| Con qué se entrena | En cada jornada, con 2023/24, 2024/25, 2025/26 y las jornadas anteriores de 2026/27, incluida la 1 |
| Modelo | El de árboles elegido con 2025/26, sin cambiar variables ni ajustes |
| Se supera | Si su RMSE, con todas las predicciones juntas, es menor que el de la referencia en las mismas filas |

El resultado vale, sea cual sea. Solo se repite si un error impide terminarla antes de ver ninguna medida.

## 7. Qué traen los datos

Comprobado el 31/12/2026 con las cuatro temporadas.

| Dato | ¿Viene? | Consecuencia |
|---|---|---|
| Posición | ✅ | Hay filtro por posición |
| Minutos de cada jornada | ✅ | Se sabe quién jugó y cuánto |
| Equipo actual | ✅ | Se muestra en la web |
| Si sigue en el juego | ✅ | Solo se predice a los activos |
| Equipo de cada jornada | ❌ | En los fichajes solo se conoce el último equipo |
| Rival y campo | ❌ | El modelo no los usa y la web no los muestra |
| Próximos partidos y fechas | ❌ | La web muestra solo el número de jornada |
| Fecha de los partidos pasados | ❌ | En la fase 4 se mide cuánto afectan los aplazados a la validación |
| Lesiones y sanciones | ❌ | Se mantiene el aviso de RF-16 |
| Todos los jugadores de temporadas pasadas | ⚠️ Faltan algunos, sobre todo al final de 2024/25 | Sus ausencias pueden parecer «no jugó». Detalle en [reglas-api.md](reglas-api.md) |

## 8. Fuera de alcance

- Mostrar en la web aciertos, jornadas pasadas o puntos reales.
- Publicar o ceder los datos de las fuentes.
- Ganar dinero con el proyecto: ni pagos ni publicidad.
- Cuentas de usuario.
- Precios de los jugadores: ninguna fuente autorizada los da.

**Más adelante, no en la primera versión:**

- Página propia de cada jugador.
- Probabilidad de 10 puntos o más.
- Mejor once de la jornada y recomendaciones para una plantilla concreta.

## 9. Por decidir

- Qué se muestra de los debutantes, los fichajes y quien vuelve tras más de 10 jornadas, que no cuentan al medir el error: en la fase 5.
- Dónde se despliega la API: en la fase 6.
- Con qué tecnología se hace la web, y si es pública o con contraseña: en la fase 7.
