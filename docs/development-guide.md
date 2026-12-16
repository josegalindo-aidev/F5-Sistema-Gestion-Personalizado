# Guía de desarrollo

- Python 3.11 o superior y entorno virtual.
- Stack acordado: FastAPI y MySQL con `mysql-connector-python`; SQL parametrizado en repositorios.
- Usa Ruff para lint y formato; añade type hints en interfaces públicas y nombres descriptivos.
- Mantén funciones enfocadas, pruebas para el comportamiento nuevo y secretos fuera del repositorio.
- Consulta `database.md` para preparar MySQL y `testing.md` para las suites y comandos.

## Definition of Done

- Criterios de aceptación satisfechos y límites de la historia claros.
- Pruebas relevantes ejecutadas y resultados reales indicados en la PR.
- Ruff sin errores y documentación afectada actualizada.
- CI verde, revisión de otra persona y conversaciones de revisión resueltas.
- La PR funcional se dirige a la rama sprint activa (ahora `sprint/2`); la promoción del sprint se revisa aparte antes de integrar en `main`.
