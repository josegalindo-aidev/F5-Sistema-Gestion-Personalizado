# WebSocket — estado integrado en `sprint/2`

## Objetivo y componentes

El canal en tiempo real reutiliza la identidad JWT y distribuye avisos de pedidos. El endpoint se registra en la aplicación principal, en `/ws`.

| Componente | Responsabilidad |
|---|---|
| `src/restaurante/api/routes/websocket.py` | Validación de origen, recepción del JWT, autenticación, caducidad y ciclo de conexión. |
| `src/restaurante/infrastructure/realtime/manager.py` | Conexiones activas de personal y grupos de clientes en memoria. |
| `src/restaurante/infrastructure/realtime/events.py` | Mensajes de evento y selección de destinatario. |
| `src/restaurante/web/websocket.js` | Cliente WebSocket reutilizable. |
| `src/restaurante/web/demo_websocket.*` | Panel aislado para probar la comunicación en tiempo real. No está enlazado: se abre en `/web/demo_websocket.html`, con su propio inicio de sesión, y opera sobre los datos reales. |
| `scripts/demo_websocket.py` | Demostración local de eventos simulados. |
| `src/restaurante/web/pedidos.*` | Gestión de pedidos del personal, con avisos en tiempo real. |

## Conexión y mensajes

El cliente abre `/ws` con el mismo host/puerto que sirve la web; al abrir, envía el JWT como primer mensaje (no como parámetro URL). El endpoint valida el `Origin` permitido por configuración actual, comprueba identidad y expiración, y cierra conexiones inválidas o caducadas. La lista de orígenes es local de desarrollo y debe revisarse antes de desplegar.

El gestor mantiene conexiones de personal y conexiones de clientes agrupadas por `cliente_id`. Los eventos definidos son `pedido_pagado` (personal), `pedido_confirmado` (cliente titular) y `pedido_finalizado` (cliente titular). Las funciones asíncronas se encuentran en `infrastructure/realtime/events.py`.

## Integración con el flujo de pedidos: pendiente

Aunque el endpoint, gestor y funciones de evento están integrados, en `sprint/2` los routers de pedidos y pagos no llaman a esas funciones tras persistir los cambios. Por tanto, el sistema todavía no envía automáticamente avisos al pagar, confirmar o finalizar. Una historia de integración deberá invocarlas solo después de una operación de base de datos exitosa y obtener `cliente_id` del pedido persistido.

## Límites

- Las conexiones viven en memoria y sirven para un único proceso de aplicación.
- No hay persistencia/reintento de notificaciones perdidas ni revocación inmediata al cambiar permisos.
- El cliente reutilizable no implementa reconexión automática.
- Las pruebas unitarias cubren endpoint, eventos y gestor; una prueba integrada de los eventos desde los endpoints de negocio aún es necesaria.
- WebSocket complementa REST y MySQL; no sustituye validación, autorización ni persistencia.
