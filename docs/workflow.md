# Flujo de trabajo del equipo

## Ramas

- `main`: version estable e integrada.
- `sprint/1`: integracion temporal del sprint; recibe las PR funcionales del sprint.
- `feature/<issue>-<descripcion>`, `fix/<issue>-<descripcion>` y `docs/<issue>-<descripcion>`: ramas cortas creadas desde `sprint/1` durante ese sprint.

## Flujo del sprint

1. Abrir la rama `sprint/1` desde el `main` estable al inicio del sprint.
2. Crear cada rama de trabajo desde `sprint/1` y mantener su PR acotada a una historia.
3. Abrir las PR funcionales con base `sprint/1`; exigir CI verde y revision de otra persona.
4. Probar `sprint/1` como iteracion completa con la base local y los pasos de `docs/database.md`.
5. Corregir defectos en ramas nuevas dirigidas a `sprint/1`.
6. Cuando el sprint este validado, abrir una PR de `sprint/1` hacia `main`, revisar el resumen completo y fusionar.

No reutilizar la rama de una persona para varios cambios sin relacion. Actualizarla con la rama base elegida antes de pedir revision. No integrar una PR con fallos de CI o conversaciones de revision pendientes.

## Pull requests

Cada PR describe el objetivo, enlaza la issue, enumera como probar el cambio y declara resultados de pytest y Ruff. Revisar tambien cambios de esquema, variables nuevas, compatibilidad con `.env.example` y documentacion. Nunca incluir `.env` ni datos personales de una instancia local.

## Commits

Usar mensajes cortos tipo Conventional Commits: `feat:`, `fix:`, `test:`, `docs:`, `refactor:` o `chore:`.
