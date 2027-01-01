# Reglas de la API de Analítica Fantasy

Resumen de la autorización que Analítica Fantasy dio por correo a fantasyMetrics, y de cómo se leen sus datos. Si este documento y el correo no coinciden, manda el correo.

## 1. Qué está permitido

| Uso | ¿Se puede? |
|---|---|
| Descargar de forma automática los puntos y su desglose desde 2023/24 | ✅ Con la key personal, hasta 60 peticiones por hora |
| Descargar los datos nuevos tras cada jornada | ✅ Con la misma key |
| Guardar los datos para entrenar modelos | ✅ |
| Publicar las predicciones propias en una web gratuita | ✅ Citando a Analítica Fantasy con un enlace |
| Publicar, ceder o revender los datos | ❌ |
| Compartir la key | ❌ |
| Ganar dinero con el proyecto | ❌ Hay que escribirles antes |

- La autorización es gratuita y vale para fantasyMetrics como **proyecto personal y gratuito**.
- **Pueden retirarla en cualquier momento.**
- El servicio está en pruebas y puede cambiar.
- **No cubre a LALIGA.** Solo autoriza el uso de su servicio. Si hiciera falta permiso de LALIGA, hay que consultarlo con ellos. Por ahora LALIGA Fantasy no ha respondido al correo enviado.

## 2. Reglas del proyecto para cumplirlo

1. La key va en `.env` y en los secretos de GitHub, como `AF_API_KEY`. Nunca en el código, los documentos, los registros de las tareas ni un chat.
2. Las respuestas descargadas y la base de datos son privadas. No se suben al repositorio, que es público.
3. Los tests usan ejemplos inventados, no respuestas reales recortadas.
4. La web y la API propia devuelven solo predicciones. Nunca puntos reales ni desgloses.
5. La web cita a Analítica Fantasy con un enlace visible.
6. Las temporadas pasadas se descargan una sola vez.
7. Ante un 401, un 403 o un 429, la tarea se detiene, avisa y no reintenta.
8. Si retiran la autorización, se paran las descargas y la web, y se les pregunta qué hacer con los datos guardados.

## 3. Cómo se piden los datos

```bash
curl -s --compressed -H "X-AF-Api-Key: $AF_API_KEY" "https://server.analiticafantasy.com/api/v1/partner/players/season?fantasy=la-liga-fantasy&season=2023" -o temporada-2023.json
```

| Parte | Significado |
|---|---|
| `X-AF-Api-Key` | La key completa, con el `afk_` del principio |
| `fantasy` | `la-liga-fantasy` |
| `season` | Año de **inicio**: 2023 es 2023/24. Sin él, llega la temporada actual |

Cada temporada llega completa en una sola respuesta. El histórico, de 2023/24 a 2025/26, son **tres peticiones**, y cada actualización de la temporada actual es una.

## 4. Cómo se leen

Comprobado el 31/12/2026 con las cuatro temporadas, de 2023/24 a 2026/27: todas traen los mismos campos.

Los datos están en `data.products[0]`: `season`, `pointsUpdatedAt`, `rounds` y `players`. Salvo `rounds`, los campos de esta tabla son de cada elemento de `players`:

| Campo | Regla |
|---|---|
| `rounds` | Lista de jornadas. Puede tener huecos por partidos adelantados |
| `points` | Sigue el orden de `rounds`. `null` significa que no tiene puntos; un 0 es una puntuación real |
| `breakdown` | Sigue el orden de `rounds`. Cada concepto es `[valor, puntos]`. Si falta un concepto, es cero |
| `marca`, en `breakdown` | Solo tiene puntos, sin valor |
| `playerId` | Identifica al jugador **entre temporadas**. Falta en algunos que ya no están en LaLiga |
| `fantasyPlayerId` | Siempre viene y no se repite dentro de la temporada. Puede cambiar de una a otra: no sirve para unirlas |
| `positionId` | 1 portero, 2 defensa, 3 centrocampista, 4 delantero, 5 entrenador |
| `teamId`, `teamName` | Equipo **actual**, no el de cada jornada |
| `isActive` | Si sigue en el juego |
| `minutes`, en `breakdown` | Minutos jugados. Quien no lo tiene no jugó, aunque tenga puntos: un suplente amonestado en el banquillo, por ejemplo |

- **«Jugar» es tener `minutes`,** no tener puntos.
- En una jornada a medias, un `null` puede ser de alguien cuyo equipo aún no ha jugado.
- Los entrenadores tienen puntos, pero no desglose.
- Quien no ha puntuado en toda la temporada no trae `breakdown` ni `totalPoints`.

- **Un campo que no aparece es un dato que no tienen.** No es un cero. La única excepción son los conceptos de `breakdown`.
- La posición en la lista no es el número de jornada: hay que leerlo siempre en `rounds`.

### Huecos en temporadas pasadas

Los puntos que hay son correctos, pero faltan jugadores. Se ve al sumar los minutos de cada equipo, que deberían rondar los 990 por partido:

| Temporada | Minutos presentes | Veces que un equipo tiene menos de 11 jugadores |
|---|---|---|
| 2023/24 | 98,8 % | 0 |
| 2024/25 | 97,0 % | 6 |
| 2025/26 | 99,2 % | 1 |
| 2026/27, hasta la jornada 17 | 99,5 % | 0 |

- **El hueco grande está al final de 2024/25:** empieza en la jornada 29, y entre la 31 y la 38 falta el 10 % de los minutos.
- En esa temporada, 33 jugadores habituales dejan de tener puntos entre las jornadas 24 y 27. En 2023/24 son 2, y en 2025/26, 6. No se conoce la causa.
- **En esos casos, no tener puntos no demuestra que no jugara.** Cómo se trata está en el apartado 6 de [requisitos.md](requisitos.md).

## 5. Cuándo se actualizan

- `pointsUpdatedAt` dice cuándo se actualizaron los puntos. El 31/12/2026 fue a las 04:32 UTC.
- Los datos de una jornada pueden tardar unos 40 minutos en aparecer.
- A veces se corrigen después. Por eso se vuelve a descargar la temporada actual y se sustituyen los valores que hayan cambiado.
