# Flujo de trabajo del equipo

## Ramas

- `main`: versión estable publicada/integrada.
- `sprint/<n>`: rama de integración y validación del sprint; ahora la iteración activa es `sprint/3`.
- `feature/<issue>-<descripcion>`, `fix/<issue>-<descripcion>`, `docs/<issue>-<descripcion>`: ramas cortas creadas desde la rama sprint en la que se integrará el trabajo.

## Flujo de una historia

1. Actualiza referencias con `git fetch origin` y parte de la rama sprint objetivo, comprobando que está al día.
2. Crea una rama de trabajo desde esa base y mantén el cambio enfocado.
3. Ejecuta las pruebas y Ruff apropiados; revisa `git diff` y `git status` para no incluir archivos ajenos ni secretos.
4. Publica la rama y abre PR con base en la rama sprint correspondiente. Incluye objetivo, issue, instrucciones de prueba y resultados.
5. Espera CI verde, revisión aprobada y conversaciones resueltas antes de integrar.
6. Valida la rama sprint como iteración completa; después, el equipo abre y revisa una PR de esa rama hacia `main`.

No sincronices ramas con merge/rebase a ciegas: confirma primero la rama actual y conserva los cambios locales no relacionados. No mezcles `sprint/0`, `sprint/1`, `sprint/2` y `sprint/3` salvo que el equipo acuerde explícitamente esa integración.

## Revisión de PR

Comprueba también cambios en DDL/seed, variables de entorno, permisos, contrato API, documentación y pruebas. Nunca incluyas `.env` ni datos personales de una instancia local.

## Commits

Usa mensajes breves y descriptivos, por ejemplo `feat:`, `fix:`, `test:`, `docs:`, `refactor:` o `chore:`. Revisa el contenido staged antes de confirmar: `git diff --cached`.
