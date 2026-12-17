# Arquitectura vigente en `sprint/2`

## Stack y persistencia

- FastAPI expone HTTP, OpenAPI y el endpoint WebSocket.
- MySQL es la base de datos; cada integrante instala una instancia local.
- `mysql-connector-python` ejecuta SQL parametrizado desde los repositorios. `src/restaurante/database/connection.py` centraliza un pool de conexiones.
- La interfaz HTML, CSS y JavaScript estática vive en `src/restaurante/web/` y se sirve bajo `/web/`.

## Componentes

| Ruta | Responsabilidad |
|---|---|
| `src/restaurante/main.py` | Crea la aplicación, registra routers y sirve la web. |
| `src/restaurante/api/routes/` | Contratos HTTP y WebSocket; validan entradas, aplican dependencias de autorización y traducen errores. |
| `src/restaurante/api/dependencies.py` y `core/` | Identidad, autorización por rol, configuración y excepciones compartidas. |
| `src/restaurante/repositories/` | SQL y operaciones CRUD/reglas asociadas a los recursos. |
| `src/restaurante/database/` | Conexión/pool hacia MySQL. |
| `src/restaurante/infrastructure/realtime/` | Gestor de conexiones y construcción/envío de eventos WebSocket. |
| `src/restaurante/web/` | Pantallas y cliente JavaScript del navegador. |
| `database/schema.sql`, `database/seed.sql` | DDL y datos de referencia compartidos. |

## Flujo y límites actuales

Las rutas llaman a repositorios; no hay una capa de servicios o modelos ORM separada en esta versión. Los repositorios no deben depender de FastAPI. La API es la frontera de autenticación/autorización y debe ocultar detalles técnicos al responder. El navegador no se conecta directamente a MySQL.

El WebSocket autenticado (`/ws`) mantiene conexiones en memoria en un único proceso. El router de pedidos envía los avisos de `infrastructure/realtime/events.py` en segundo plano, después de guardar el pago, la asignación o el cambio de estado; si el envío falla, se registra y la operación se mantiene. La entrega de notificaciones no sustituye la persistencia en MySQL.

## Registro de actividad

`core/logging_config.py` configura el logger `restaurante` (consola y `log/app.log`) y `api/request_logging.py` registra las peticiones y la causa de los errores 500.

## Estructura de trabajo

Antes de introducir otra capa o tecnología, justificarla dentro de una historia, documentar la decisión en `decisions/ADR.md` y añadir pruebas. No mantener carpetas vacías como arquitectura futura.
