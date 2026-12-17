# Retrospectivas de sprint

## Sprint 1

**Periodo:** 24 de noviembre – 11 de diciembre de 2026
**Fecha de revisión:** 17 de diciembre de 2026
**Participantes:** Jose, Yang, Marco y Ahmed
**Resultado:** versión 0.1.0 integrada en `main` ([PR 19](https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado/pull/19))

### Qué se entregó
- Estructura del proyecto, selección de tecnologías y plantillas de issue y PR.
- Esquema MySQL, datos de ejemplo y repositorios de las entidades principales.
- Autenticación con Argon2id y JWT, y pool de conexiones.
- API de autenticación, platos, consulta de menús y registro de clientes.
- Interfaz pública: inicio, platos y menús activos.
- CI con GitHub Actions y 22 funciones de prueba, unitarias y de integración.

### Qué quedó pendiente al cierre
- Pedidos y pagos tenían repositorio, pero no API.
- Las rutas de platos y menús no aplicaban todavía los permisos por rol.
- Sin avisos en tiempo real ni pantallas de inicio de sesión.

### Qué ha funcionado bien
- Trabajar con una rama de sprint (`sprint/1`) y promoverla a `main` mediante una única PR.
- Incorporar la CI antes de integrar las funcionalidades; las ejecuciones de `sprint/1` terminaron en verde.
- Repartir el trabajo entre varias personas sobre una base común.
- Fijar por escrito el alcance y los criterios de aceptación del inicio y el catálogo de menús antes de integrarlos.

### Qué mejorar
- **Integración concentrada al final:** las PR 16, 17, 18 y 19 se integraron el último día.
- **Revisión entre compañeros:** el viernes 11-12-2026, revisión de las PR del sprint.
- **Descripciones de PR:** alguna se envió con la plantilla sin completar o con casillas sin marcar.
- **Seguimiento:** al cierre, casi todas las issues seguían abiertas, por lo que no reflejaban el avance.
- **Ramas de destino:** las primeras PR fueron directamente a `main`, antes de acordar la rama de sprint, y una se cerró sin integrar (PR 13).

### Aprendizajes
- Acordar pronto el flujo de ramas y los contratos entre API e interfaz evita rehacer integraciones.
- Tener repositorios no basta: una funcionalidad no está terminada hasta que se puede usar y probar desde la API.
- La CI aporta más cuanto antes existe.

### Acciones
El estado refleja la situación de `sprint/2` al cierre del sprint 2.

| Acción | Responsable | Fecha | Estado |
|---|---|---|---|
| Aplicar permisos por rol en las rutas de la API | Equipo | Sprint 2 | Hecha |
| Publicar la API de pedidos y pagos | Equipo | Sprint 2 | Hecha |
| Ampliar las pruebas e incluir MySQL en la CI | Equipo | Sprint 2 | Hecha |
| Exigir al menos una revisión antes de integrar | Equipo | Próxima iteración | Pendiente |
| Integrar en PR pequeñas a lo largo del sprint | Equipo | Próxima iteración | Pendiente |
| Actualizar issues y tablero al integrar cada PR | Equipo | Próxima iteración | Pendiente |

## Sprint 2

**Periodo:** 12 – 17 de diciembre de 2026
**Fecha de revisión:** 17 de diciembre de 2026
**Participantes:** Jose, Yang, Marco y Ahmed
**Resultado:** funcionalidades integradas en `sprint/2`

### Código añadido

| Área | Qué se incorporó | Dónde |
|---|---|---|
| Pedidos y pagos | API para crear, pagar, cancelar, reclamar y finalizar pedidos, y consultar pagos | `api/routes/pedidos.py`, `pagos.py` |
| Gestión | API de empleados, usuarios y roles; ampliación de clientes y menús con permisos por rol | `api/routes/` |
| Caja y exportaciones | Cierre de caja y descarga en CSV | `api/routes/caja.py`, `exportaciones.py` |
| Tiempo real | Canal WebSocket autenticado, gestor de conexiones y avisos de pedido pagado, confirmado y finalizado | `api/routes/websocket.py`, `infrastructure/realtime/` |
| Acceso en la web | Registro, inicio de sesión y sesión según el rol | `web/login.html`, `register.html`, `auth.js` |
| Operativa en la web | Pedido y pago desde el catálogo, gestión de pedidos del personal y cierre de caja | `web/menus.js`, `pedidos.*`, `cierre-caja.*` |
| Robustez | Cierre seguro de recursos tras guardar y espera cuando no hay conexiones libres | `database/cleanup.py`, `connection.py` |
| Registro de actividad | Peticiones y causa de los errores en consola y en `log/app.log` | `core/logging_config.py`, `api/request_logging.py` |
| Calidad | Pruebas unitarias y de integración (flujos, concurrencia y transacciones) e informe de cumplimiento | `tests/`, `scripts/informe_pruebas.py` |

Las rutas de código son relativas a `src/restaurante/`, salvo `tests/` y `scripts/`.

### Resultado de las pruebas

Último informe de pruebas del sprint (commit `1cf1d58`, 17 de diciembre de 2026): **CUMPLE**.

| Suite | Superadas | Cobertura |
|---|---|---|
| Unitarias | 750 de 750 | 95,9 % |
| Integración | 40 de 40 | 69,2 % |
| Combinada (mínimo 90 %) | 790 de 790 | 96,7 % |
| JavaScript | 4 de 4 | No se mide |

### Qué ha funcionado bien
- Se completaron las tres acciones técnicas del sprint 1: permisos por rol, API de pedidos y pagos, y más pruebas con MySQL en la CI.
- Las pruebas contra MySQL permitieron detectar y corregir fallos reales, como el error al agotarse las conexiones.
- Entregar cambios acotados mediante PR con la CI como comprobación previa.

### Qué mejorar
- **Integración concentrada al final:** 13 de las 14 PR hacia `sprint/2` y sus ramas se integraron los días 16 y 17.
- **Integración entre capas:** los avisos en tiempo real y la pantalla de pedidos del personal no quedaron conectados hasta el último día.
- **Revisión entre compañeros:** Revisión del 16-12-2026 de las PR, pero posteriormente se ajustaron el día de la entrega 17-12-2026.
- **Documentación:** quedó desactualizada respecto al código hasta el cierre, priorizamos código funcionando antes que documentación.

### Aprendizajes
- Una funcionalidad hay que cerrarla de extremo a extremo: base de datos, API, interfaz y pruebas.
- Probar con la base de datos real descubre problemas que las pruebas con dependencias simuladas no muestran.
- Actualizar la documentación en la misma PR evita una puesta al día al final.

### Acciones
| Acción | Responsable | Fecha | Estado |
|---|---|---|---|
| Carrito, historial, perfil y elección del método de pago para el cliente | Equipo | Próxima iteración | Pendiente |
| Detalle e historial de pedidos para el personal | Equipo | Próxima iteración | Pendiente |
| Pantallas de administración | Equipo | Próxima iteración | Pendiente |
| Registro de actividad (logging) básico | Equipo | Sprint 2 | Hecha |
| Caché de respuestas | Equipo | Próxima iteración | Pendiente |
| Despliegue en la nube e integración con servicios externos | Equipo | Próxima iteración | Pendiente |
