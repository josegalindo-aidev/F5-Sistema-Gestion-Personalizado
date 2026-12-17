# Pruebas

## Organización actual

| Suite | Ubicación | Alcance |
|---|---|---|
| Unitarias de API | `tests/unit/api/` y `tests/unit/test_api_*.py` | Validación de HTTP, permisos y traducción de errores, con dependencias simuladas cuando aplica. |
| Unitarias de backend | `tests/unit/backend/` | Reglas de repositorio y eventos/gestor realtime sin requerir el flujo HTTP completo. |
| Unitarias web | `tests/unit/web/` | Comportamiento verificable de la web desde Python. |
| Integración | `tests/integration/` | API, repositorios/MySQL local y recursos web según cada prueba. |

Pytest define los marcadores `unit` e `integration` en `pyproject.toml`. Usa `-m` para seleccionar una suite. Las pruebas de integración que consultan MySQL necesitan una base local creada y datos cargados; no confundas una prueba con datos reales con una prueba unitaria.

## Comandos

```bash
python -m pytest -m unit -v
python -m pytest -m integration -v
python -m pytest -v
python -m pytest --cov=restaurante
ruff check .
ruff format --check .
```

La suite completa puede intentar conectarse a MySQL en integración. La cobertura combinada de líneas y ramas debe ser al menos del 90 % (`fail_under` en `pyproject.toml`); el comando con `--cov` falla por debajo, también si se ejecuta solo una parte de las pruebas. No publiques números de tests/cobertura en documentación permanente sin indicar commit y comando ejecutado. Los tests JavaScript de `tests/frontend/` no se ejecutan con pytest: usan el runner de Node 22 y la CI los lanza en el job `frontend`.

```bash
node --test tests/frontend/*.test.cjs
```

Sin Node instalado, con Docker:

```bash
docker run --rm --network none -v "$PWD:/w:ro" -w /w node:22-alpine sh -c "node --test tests/frontend/*.test.cjs"
```

Para obtener un informe conjunto de las tres suites, con veredicto y cobertura, usa `python scripts/informe_pruebas.py` (ver `scripts/README.md`).

## Procesos de negocio contra MySQL

`tests/integration/flows/` recorre por la API, con inicio de sesión real, el ciclo completo de un pedido; las altas, cambios y bajas de clientes, empleados, platos y menús; y el cierre de caja con sus exportaciones.

También comprueban la concurrencia (dos pagos o dos reclamaciones del mismo pedido y pedidos simultáneos, reteniendo desde otra conexión el bloqueo que necesita la aplicación) y las transacciones (un disparador de MySQL hace fallar un paso intermedio y se verifica que no queden datos a medias). Requieren un usuario que pueda leer `performance_schema` y crear disparadores.

**Estas pruebas vacían todas las tablas.** Se omiten salvo que `PRUEBAS_BD_DESECHABLE=1` declare que la base configurada se puede destruir. El script de informe (con su MySQL temporal) y la CI ya lo definen. No la definas en `.env` ni la uses con una base cuyos datos quieras conservar.

## Criterios

- Las unitarias no dependen de la instancia MySQL personal.
- Las integraciones prueban los límites entre módulos reales e indican sus requisitos.
- Cada cambio de contrato o permiso añade pruebas relevantes.
- Ejecuta la regresión pertinente antes de solicitar revisión y reporta errores o advertencias observados, sin ocultarlos.
