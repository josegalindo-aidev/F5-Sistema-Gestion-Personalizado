# API REST vigente en `sprint/2`

La referencia ejecutable del contrato es OpenAPI, servida por FastAPI en `/docs` y `/openapi.json`. Las rutas se publican desde la raíz; actualmente **no** tienen prefijo `/api/v1`.

## Recursos registrados

| Ruta base | Operaciones disponibles |
|---|---|
| `/auth` | `POST /login`, `GET /me` |
| `/platos` | Listar y consultar; administración mediante creación, actualización y borrado |
| `/menus` | Listar y consultar; administración mediante creación, actualización y retirada |
| `/clientes` | Registro público; consulta y gestión con permisos |
| `/empleados` | Consulta y administración |
| `/usuarios` y `/roles` | Consulta administrativa |
| `/pedidos` | Consulta, creación, pago simulado, cancelación, asignación y cambio de estado |
| `/pagos` | Consulta de pagos |
| `/caja/cierre` | Consulta de cierre de caja |
| `/exportaciones/{recurso}` | Exportación CSV de recursos permitidos |
| `/ws` | Canal WebSocket autenticado (no es HTTP REST) |

Las rutas concretas, parámetros, cuerpos, respuestas, validaciones y permisos deben contrastarse con `/docs`; este resumen no sustituye OpenAPI. Para menús, las consultas públicas devuelven activos por defecto; solo el personal puede solicitar inactivos. Las operaciones de escritura requieren los permisos definidos en cada router.

## Convenciones observadas

- JSON para las operaciones HTTP, salvo el login OAuth2 (`application/x-www-form-urlencoded`) y las exportaciones CSV.
- Los errores de validación de negocio se traducen en respuestas HTTP; las respuestas de error de base de datos no deben divulgar SQL ni credenciales.
- El backend calcula importes de pedidos y pagos. El pago es una operación simulada, no una pasarela bancaria.
- Los endpoints de lista usan filtros y paginación cuando están definidos en el router.

## Evolución

Si se decide adoptar `/api/v1`, debe registrarse como cambio de contrato y coordinarse con el frontend. No añadir el prefijo solo a la documentación: primero debe implementarse y probarse en la aplicación.
