# Guía de trabajo

`main` siempre funciona y es la única rama permanente. Cada bloque de trabajo, como una fase o una parte grande de ella, va en una rama con varios commits y entra con `git merge --no-ff`, sin *pull requests*.

## Reparto

- **Claude** escribe código, tests y documentos, ejecuta las comprobaciones y propone los commits. No hace commits, ramas, *merges* ni *push*.
- **El autor** planea y establece los artefactos a construir, revisa los cambios y hace todo lo de git.

## Nombres

- Ramas, una por bloque: `feat/esquema-sql`, `fix/lectura-puntos`, `docs/readme`.
- Commits con prefijo: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `ci:` o `chore:`.
- Cada commit es un cambio completo y deja los tests en verde.

## Lo que nunca se sube

El repositorio es público, y los registros de GitHub Actions también.

- Claves: van en `.env` y en los secretos de GitHub.
- Respuestas de las fuentes, volcados de la base o tablas con sus datos.
- Nombres de jugadores, puntos o desgloses reales en tests, documentos, cuadernos o mensajes de las tareas.

## Ciclo de una rama

1. Crear la rama desde `main` actualizada:

   ```bash
   git switch main
   git pull --ff-only
   git switch -c feat/mi-tarea
   ```

2. Revisar los cambios con `git status` y `git diff`, añadirlos y hacer los commits.

3. Comprobar en local:

   ```bash
   uv run ruff check && uv run ruff format --check && uv run pytest
   ```

4. Subir la rama y esperar a que las comprobaciones salgan en verde:

   ```bash
   git push -u origin feat/mi-tarea
   ```

5. Integrar, subir y borrar la rama:

   ```bash
   git switch main
   git merge --no-ff feat/mi-tarea
   git push
   git branch -d feat/mi-tarea
   git push origin --delete feat/mi-tarea
   ```
