# Nivel de cumplimiento

Requisitos del [enunciado del ejercicio](https://github.com/Factoria-F5-madrid/IA-Project-CRUD) frente al código del sprint 2. Revisado el 17 de diciembre de 2026.

✅ Cumplido · ⚠️ Parcial · ❌ No cumplido

## Resumen

| Nivel | Cumplidos | Parciales | No cumplidos |
|---|---|---|---|
| Esencial | 7 de 8 | 1 | 0 |
| Medio | 5 de 5 | 0 | 0 |
| Avanzado | 3 de 4 | 0 | 1 |
| Experto | 2 de 4 | 0 | 2 |

## Nivel Esencial

| Requisito | Estado | Evidencia |
|---|---|---|
| Mínimo 3 tablas relacionadas | ✅ | Nueve tablas en `database/schema.sql` |
| API REST con operaciones CRUD básicas | ✅ | Platos, menús, clientes y empleados |
| Tests unitarios para cada endpoint | ✅ | `tests/unit/` |
| Documentación en Markdown | ✅ | [README](../README.md) y `docs/` |
| Gestión de proyecto con Kanban | ⚠️ | [Tablero](https://github.com/users/josegalindo-aidev/projects/2/views/1) con [historias de usuario](historias-de-usuario.md); es privado y requiere acceso |
| Variables de entorno para datos sensibles | ✅ | `.env`, con `.env.example` de plantilla |
| Logging básico | ✅ | Consola y `log/app.log` |
| Manejo de excepciones simple | ✅ | `core/exceptions.py` y traducción a errores HTTP |

## Nivel Medio

| Requisito | Estado | Evidencia |
|---|---|---|
| Base de datos de 5 tablas o más | ✅ | Nueve tablas |
| Documentación interactiva (Swagger) | ✅ | `/docs` |
| Errores con códigos HTTP apropiados | ✅ | 400, 401, 403, 404, 409, 422 y 500 |
| Exportación de datos a CSV | ✅ | `/exportaciones/{recurso}` |
| Filtrado y paginación en endpoints GET | ✅ | Listados principales |

## Nivel Avanzado

| Requisito | Estado | Evidencia |
|---|---|---|
| Autenticación con JWT | ✅ | `/auth/login` y `/auth/me` |
| Roles de usuario y permisos | ✅ | `cliente`, `empleado` y `admin` |
| Caché de respuestas | ❌ | [Issue 42](https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado/issues/42) |
| WebSockets para tiempo real | ✅ | [Avisos de pedidos](WEBSOCKET.md) |

## Nivel Experto

| Requisito | Estado | Evidencia |
|---|---|---|
| Contenedorización con Docker | ✅ | [Docker Compose](docker.md) |
| Despliegue en la nube | ❌ | Sin desplegar |
| Integración con servicios externos | ❌ | El pago es simulado y los avisos son internos |
| Interfaz de usuario básica | ✅ | Páginas web en `/web/` |

## Entregables

| Entregable | Estado | Dónde |
|---|---|---|
| Diagrama ER | ✅ | [Diagrama](diseño_Diagrama_ER_versión_final.jpg) |
| Repositorio con el código | ✅ | GitHub |
| Documentación de la API | ✅ | Swagger en `/docs` y [resumen](api.md) |
| Suite de pruebas completa y pasando | ✅ | 750 unitarias, 40 de integración y 4 de JavaScript; 96,7 % de cobertura combinada |
| Retrospectiva | ✅ | [Retrospectivas](retrospective.md) |
| Tablero Kanban con historias de usuario | ⚠️ | Acceso restringido |
