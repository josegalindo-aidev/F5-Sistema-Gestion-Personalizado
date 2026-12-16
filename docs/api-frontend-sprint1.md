# Contrato API consumido por el frontend — estado de `sprint/2`

El nombre de este archivo conserva la referencia histórica a Sprint 1; su contenido describe el contrato integrado en `sprint/2`. La especificación exacta disponible en ejecución está en `/docs`.

## Cliente

- `GET /menus` y `GET /menus/{menu_id}` permiten consultar el catálogo activo sin autenticación. La lista pagina con `limit` y `offset`; el personal autenticado puede solicitar menús inactivos mediante `menu_activo=0`.
- `POST /clientes` registra una cuenta de cliente. No se debe enviar un rol ni confiar al cliente la determinación de precios o permisos.
- `POST /auth/login` recibe `application/x-www-form-urlencoded`; `username` contiene el email y `password` la contraseña. Devuelve un JWT.
- `GET /auth/me` devuelve la identidad asociada a un token válido. Las rutas protegidas reciben `Authorization: Bearer <token>`.
- `POST /pedidos` crea un pedido para el cliente autenticado. El backend determina cliente e importe.
- `GET /pedidos`, `GET /pedidos/{pedido_id}` y `DELETE /pedidos/{pedido_id}` permiten consultar y, cuando las reglas lo permiten, cancelar pedidos propios.
- `POST /pedidos/{pedido_id}/pago` registra un pago simulado (`efectivo` o `tarjeta`); `GET /pedidos/{pedido_id}/pago` consulta el pago.
- `GET` y `PATCH /clientes/{cliente_id}` permiten al cliente consultar o actualizar su perfil propio; las capacidades administrativas se rigen por el router.

## Personal y administración

- Los routers `/pedidos`, `/platos`, `/menus`, `/clientes`, `/empleados`, `/usuarios`, `/pagos`, `/caja` y `/exportaciones` incluyen operaciones de consulta o gestión con permisos distintos por operación.
- El personal puede gestionar el flujo de pedidos asignables. La administración de recursos y las exportaciones están restringidas según rol.
- No deduzcas permisos solo de la navegación web: el backend es la autoridad. Consulta `/docs` y las dependencias de cada ruta antes de integrar una pantalla nueva.

## Estados y errores

Las respuestas correctas suelen usar `200` o `201`. Según operación pueden aparecer `400`/`422` por datos inválidos, `401` sin autenticación válida, `403` por permisos, `404` por recurso inexistente, `409` por conflicto de negocio y `500` ante un error interno. No se debe mostrar al usuario SQL, trazas ni detalles internos.

## Estado de integración

El frontend estático y los routers de autenticación, menús, pedidos y administración están presentes en `sprint/2`. Esto no significa que cada flujo haya sido validado end-to-end en todos los roles. Para cambios de interfaz, añadir pruebas de ruta/recursos y verificar manualmente los flujos que cambien; no afirmar cobertura funcional que no se haya ejecutado.
