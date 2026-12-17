# Índice y estado de la documentación

Este índice distingue documentación operativa del estado integrado en `sprint/2`, decisiones históricas y propuestas de producto. El código y OpenAPI son la fuente de verdad para el comportamiento implementado. Los PDF e imágenes se conservan como material de referencia; no se reescriben para aparentar que fueron creados para la versión actual.

## Guías operativas vigentes

- [Arquitectura](architecture.md): componentes y límites actuales.
- [API REST](api.md): inventario resumido; contrato detallado en `/docs`.
- [Contrato API consumido por frontend](api-frontend-sprint1.md): contenido actualizado al estado de Sprint 2; el nombre del archivo conserva el origen.
- [Base de datos](database.md): esquema, seed y preparación de MySQL local.
- [Autenticación del frontend](authentication-frontend.md): sesión, JWT y límites de autorización cliente-servidor.
- [Pruebas](testing.md): estructura de pruebas y comandos.
- [Desarrollo](development-guide.md): criterios de calidad del cambio.
- [Flujo de trabajo](workflow.md): ramas y PR para la iteración activa.
- [WebSocket](WEBSOCKET.md): endpoint, eventos y limitaciones de integración.

## Decisiones y registros

- [ADR](decisions/ADR.md): decisión de stack actual; fecha y decisores originales por confirmar.
- [Distribución de responsabilidades](decisions/Distribucion_responsabilidades.md): reparto de áreas entre los integrantes.
- [Guía de inicio y menús](decisions/Guia_frontend_inicio_navegacion_menus.md): decisión histórica de Sprint 1, con enlace a documentación actual.
- [Retrospectiva](retrospective.md): retrospectivas de los sprints 1 y 2.
- [Historias de usuario](historias-de-usuario.md): necesidades y criterios de aceptación.
- [Nivel de cumplimiento](NIVEL_CUMPLIMIENTO.md): requisitos del ejercicio y su estado.

## Visión, propuestas y material histórico

| Archivo | Estado y uso recomendado |
|---|---|
| `Propuesta_Enfoque_Desarrollo.pdf` | Propuesta inicial de arquitectura. Histórica; propone capas que no existen en la implementación actual. Contrastar con `architecture.md`. |
| `Restaurante_Progreso_y_Arquitectura_ES_EN.pdf` | Foto de progreso anterior a Sprint 2. Conservar como registro fechado; no usar como estado actual. |
| `business/01_RESTAURANT_BUSINESS_VISION.pdf` | Visión y flujos objetivo del producto. Sigue como referencia de alcance; no equivale a una lista de funcionalidades entregadas. |
| `business/03_RESTAURANT_API_INTEGRATION.pdf` | Propuesta inicial de integración API. Su inventario quedó superado; contrastar rutas con `/docs` y `api.md`. |
| `business/04_RESTAURANT_FRONTEND_GUIDE_FINAL.pdf` | Guía de diseño y objetivos frontend. Distinguir pantallas propuestas, mocks y comportamiento integrado; alinear sesión/API con esta rama. |
| `business/02_RESTAURANT_API_BACKEND_INTEGRATION.png` | Diagrama conceptual de interfaces, API, backend y MySQL. Actualizar responsables y módulos si se vuelve a exportar. |
| `restaurante_Diagrama_ER.png` | Exportación ER anterior. Mantener como histórico si se conserva el diagrama v14. |
| `diseño_Diagrama_ER_versión_final.jpg` | Diagrama ER v14 de nueve tablas. Verificar restricciones frente a `database/schema.sql` al regenerarlo. |

## Cómo mantenerlo

Al actualizar un documento, indicar la versión/fecha de referencia, diferenciar comportamiento implementado de objetivo futuro y enlazar el código fuente pertinente. No copiar a las guías resultados de pruebas de otra revisión sin identificarlos como históricos. Antes de cambiar decisiones de equipo o asignar responsables, confirmarlo con el equipo.
