# Retrospectivas de sprint

## Sprint 1

> **Borrador pendiente de revisión por el equipo.** Se ha redactado a partir del historial del repositorio (commits, PR, issues y CI), no de una reunión. Las valoraciones son propuestas: confirmarlas, corregirlas o eliminarlas.

**Periodo:** 24 de noviembre – 11 de diciembre de 2026
**Fecha de revisión:** pendiente
**Participantes:** pendiente (con commits en el sprint: Jose, Yang y Marco)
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
- **Revisión entre compañeros:** no consta ninguna revisión registrada en las PR del sprint.
- **Descripciones de PR:** alguna se envió con la plantilla sin completar o con casillas sin marcar.
- **Seguimiento:** al cierre, casi todas las issues seguían abiertas, por lo que no reflejaban el avance.
- **Ramas de destino:** las primeras PR fueron directamente a `main`, antes de acordar la rama de sprint, y una se cerró sin integrar (PR 13).

### Aprendizajes
- Acordar pronto el flujo de ramas y los contratos entre API e interfaz evita rehacer integraciones.
- Tener repositorios no basta: una funcionalidad no está terminada hasta que se puede usar y probar desde la API.
- La CI aporta más cuanto antes existe.

### Acciones
El estado refleja la situación de `sprint/2` al redactar este borrador.

| Acción | Responsable | Fecha | Estado |
|---|---|---|---|
| Aplicar permisos por rol en las rutas de la API | Por acordar | Sprint 2 | Hecha |
| Publicar la API de pedidos y pagos | Por acordar | Sprint 2 | Hecha |
| Ampliar las pruebas e incluir MySQL en la CI | Por acordar | Sprint 2 | Hecha |
| Exigir al menos una revisión antes de integrar | Por acordar | Por acordar | Pendiente |
| Integrar en PR pequeñas a lo largo del sprint | Por acordar | Por acordar | Pendiente |
| Actualizar issues y tablero al integrar cada PR | Por acordar | Por acordar | Pendiente |

## Sprint 2

**Fecha de revisión:** pendiente
**Participantes:** pendiente

### Qué ha funcionado bien
- Pendiente.

### Qué mejorar
- Pendiente.

### Aprendizajes
- Pendiente.

### Acciones
| Acción | Responsable | Fecha | Estado |
|---|---|---|---|
| Pendiente | Pendiente | Pendiente | Pendiente |
