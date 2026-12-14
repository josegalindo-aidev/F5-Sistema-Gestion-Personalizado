# WebSocket — Comunicación en tiempo real

**Autora:** Yang

**Rama:** `feature/websocket`

**Rama de destino:** `sprint/2`

**Fecha:** 14/12/2026

## 1. Objetivo

Implementar un sistema de comunicación en tiempo real entre clientes y personal del restaurante mediante WebSocket, reutilizando el sistema existente de autenticación JWT y autorización por roles.

El módulo se ha desarrollado de forma independiente para facilitar su posterior integración con las API de pedidos y pagos.

No se han modificado el esquema de la base de datos, los datos iniciales ni los repositorios existentes.

## 2. Componentes implementados

| Componente | Responsabilidad |
|---|---|
| `manager.py` | Gestión de conexiones activas y distribución de mensajes. |
| `events.py` | Encapsulación de eventos de negocio. |
| `api/routes/websocket.py` | Endpoint WebSocket, autenticación y seguridad. |
| `websocket.js` | Cliente JavaScript reutilizable. |
| `demo_websocket.py` | Aplicación independiente para demostrar el funcionamiento. |
| `demo_websocket.html` | Interfaz de demostración. |
| `demo_websocket.js` | Autenticación, conexión y simulación de eventos. |

## 3. Endpoint WebSocket

Ruta:

`/ws`

Proceso de conexión:

1. Validar el Origin de la solicitud.
2. Aceptar la conexión WebSocket.
3. Recibir el JWT como primer mensaje.
4. Validar el token y comprobar la identidad del usuario.
5. Registrar la conexión en el ConnectionManager.
6. Confirmar la conexión autenticada.
7. Mantener la conexión hasta la desconexión o expiración del JWT.
8. Eliminar la conexión del gestor.

No se transmite el JWT mediante parámetros de la URL.

## 4. Gestión de conexiones

El ConnectionManager mantiene dos grupos de conexiones:

- `personal_connections`: conexiones de empleados y administradores.
- `cliente_connections`: conexiones de clientes agrupadas por `cliente_id`.

Un mismo cliente puede mantener varias conexiones simultáneas.

Las notificaciones privadas se envían únicamente a las conexiones asociadas al identificador del cliente destinatario.

## 5. Eventos de negocio

| Evento | Destinatarios |
|---|---|
| `pedido_pagado` | Empleados y administradores conectados. |
| `pedido_confirmado` | Cliente asociado al pedido. |
| `pedido_finalizado` | Cliente asociado al pedido. |

Las funciones de notificación se encuentran en:

`restaurante.infrastructure.realtime.events`

Funciones disponibles:

- `notificar_pedido_pagado(pedido_id)`
- `notificar_pedido_confirmado(pedido_id, cliente_id)`
- `notificar_pedido_finalizado(pedido_id, cliente_id)`

Las tres funciones son asíncronas.

## 6. Instrucciones de integración

### 6.1. Importación

```python
from restaurante.infrastructure.realtime.events import (
    notificar_pedido_pagado,
    notificar_pedido_confirmado,
    notificar_pedido_finalizado,
)
```

### 6.2. Pago registrado correctamente

Después de registrar y confirmar el pago en la base de datos:

```python
await notificar_pedido_pagado(pedido_id)
```

El personal conectado recibirá una notificación en tiempo real.

### 6.3. Pedido confirmado correctamente

Después de confirmar el pedido en la base de datos:

```python
await notificar_pedido_confirmado(
    pedido_id,
    cliente_id,
)
```

### 6.4. Pedido finalizado correctamente

Después de finalizar el pedido en la base de datos:

```python
await notificar_pedido_finalizado(
    pedido_id,
    cliente_id,
)
```

### 6.5. Consideraciones importantes

- Las notificaciones deben ejecutarse después de que la operación correspondiente se haya confirmado correctamente en la base de datos.
- El `cliente_id` debe obtenerse del pedido real, no de un identificador proporcionado libremente por el frontend.
- Los ejemplos anteriores corresponden a endpoints asíncronos.
- Si los repositorios realizan operaciones síncronas y bloqueantes, se recomienda ejecutarlas mediante `run_in_threadpool` desde los endpoints asíncronos.
- WebSocket complementa las API REST y no sustituye la persistencia ni las reglas de negocio.

## 7. Integración con el frontend

El archivo `websocket.js` proporciona un cliente JavaScript reutilizable para establecer la conexión, enviar el JWT, recibir mensajes JSON y cerrar la conexión.

El frontend definitivo deberá utilizar los eventos recibidos para actualizar las interfaces correspondientes.

Por ejemplo:

- `pedido_pagado`: actualizar la lista de pedidos del personal.
- `pedido_confirmado`: actualizar el estado del pedido del cliente.
- `pedido_finalizado`: actualizar el estado final del pedido.

Se recomienda consultar nuevamente la API REST cuando sea necesario recuperar el estado actualizado de los datos.

## 8. Ejecución de la demostración

Instalar las dependencias actualizadas del proyecto.

Desde la raíz del repositorio:

```bash
python -m uvicorn scripts.demo_websocket:app --reload
```

Abrir:

`http://127.0.0.1:8000/web/demo_websocket.html`

Utilizar distintas ventanas del navegador para iniciar sesión como cliente y empleado.

La demostración permite simular los tres eventos de negocio sin modificar pedidos ni pagos reales en la base de datos.

Las rutas de simulación pertenecen exclusivamente a la aplicación de demostración y no deben incorporarse a la aplicación de producción.

## 9. Seguridad implementada

- Autenticación mediante JWT.
- Comprobación de identidad y rol.
- Aislamiento de mensajes entre clientes.
- Tiempo máximo de autenticación de 10 segundos.
- Desconexión automática al expirar el JWT.
- Validación del Origin.
- Limpieza de conexiones desconectadas.
- Eliminación de conexiones fallidas durante el envío.

Los orígenes permitidos actualmente corresponden al entorno de desarrollo local:

- `http://127.0.0.1:8000`
- `http://localhost:8000`

Esta configuración deberá adaptarse al entorno de despliegue. En producción se recomienda utilizar HTTPS y WSS.

## 10. Pruebas automatizadas

Se han añadido 25 pruebas unitarias.

| Archivo | Pruebas superadas |
|---|---:|
| `test_websocket_manager.py` | 14/14 |
| `test_websocket_events.py` | 3/3 |
| `test_api_websocket_unit.py` | 8/8 |
| **Total** | **25/25** |

Ejecución conjunta con las pruebas unitarias existentes:

```bash
python -m pytest tests/unit -m unit -q
```

Resultado obtenido:

```text
42 passed, 6 deselected in 4.34s
```

Las pruebas del endpoint utilizan autenticación simulada para evitar operaciones reales sobre MySQL.

Durante la ejecución se ha observado una excepción de Windows (`0xc0000139`) relacionada con la carga de la extensión C de MySQL Connector. La ejecución de las pruebas ha finalizado correctamente, aunque la causa de esta incidencia permanece pendiente de diagnóstico.

## 11. Limitaciones actuales

- Pendiente de integración con las API reales de pedidos y pagos.
- Pendiente de integración con las interfaces definitivas.
- Gestión de conexiones en memoria, diseñada para un único proceso.
- Sin persistencia ni recuperación de notificaciones perdidas.
- Sin reconexión automática del cliente JavaScript.
- Sin revocación inmediata de conexiones por cambios de permisos.
- Configuración de Origin pendiente de adaptación al despliegue.
- Pendiente de validación integral tras la unión de las ramas del equipo.

## 12. Estado de entrega

El módulo WebSocket se entrega implementado, probado de forma independiente y preparado para su integración con el sistema de gestión del restaurante.

Las reglas de negocio y la persistencia de datos permanecen bajo la responsabilidad de las API y los repositorios correspondientes.