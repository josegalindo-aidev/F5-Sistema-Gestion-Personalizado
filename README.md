
# 🚀 Sistema de Gestión Personalizado

**Solución de software para digitalizar y optimizar la gestión de pequeños y medianos negocios.**
Proyecto basado en el [enunciado del ejercicio](https://github.com/Factoria-F5-madrid/IA-Project-CRUD), aplicado a la gestión de un restaurante.

![Estado](https://img.shields.io/badge/Versión-Sprint%202-blue)
![Metodología](https://img.shields.io/badge/Metodología-TDD%20%7C%20Agile-green)

Stack: Python, FastAPI y MySQL. Cada integrante usa su propia base de datos local; el repositorio comparte el esquema y los datos de ejemplo, nunca credenciales.

---

## 📋 Contenido

1. [Descripción del proyecto](#1-descripción-del-proyecto)
2. [Problema que resuelve](#2-problema-que-resuelve)
3. [Objetivos y funcionalidades](#3-objetivos-y-funcionalidades)
4. [Arquitectura del sistema](#4-arquitectura-del-sistema)
5. [Tecnologías](#5-tecnologías)
6. [Modelo entidad-relación](#6-modelo-entidad-relación)
7. [Instalación y configuración](#7-instalación-y-configuración)
8. [Ejecución del proyecto](#8-ejecución-del-proyecto)
9. [Pruebas y calidad](#9-pruebas-y-calidad)
10. [Documentación](#10-documentación)
11. [Equipo de desarrollo](#11-equipo-de-desarrollo)
12. [Metodología de trabajo](#12-metodología-de-trabajo)
13. [Roadmap y estado del proyecto](#13-roadmap-y-estado-del-proyecto)

---

## 1. Descripción del proyecto

Sistema de Gestión Personalizado facilita la digitalización y gestión de pequeños y medianos negocios. Esta versión lo aplica a un restaurante: carta y menús, clientes, empleados, pedidos, pagos simulados y cierre de caja.

El proyecto se ha desarrollado con una arquitectura mantenible, pruebas automatizadas, integración continua y una metodología de trabajo ágil.

## 2. Problema que resuelve

Muchos pequeños y medianos negocios gestionan sus operaciones mediante herramientas dispersas, hojas de cálculo o procedimientos manuales. Esto puede provocar:

- Información duplicada o desactualizada.
- Dificultades para mantener la trazabilidad de los datos.
- Procesos manuales susceptibles de errores.
- Falta de centralización de la información.
- Dificultades para consultar y gestionar los datos del negocio.

El proyecto aborda estas necesidades mediante una solución centralizada.

## 3. Objetivos y funcionalidades

### Objetivos principales

- Centralizar la información relevante para el negocio.
- Digitalizar los procesos de gestión prioritarios.
- Facilitar el acceso, consulta y mantenimiento de los datos.
- Construir una solución modular y mantenible.
- Garantizar la calidad mediante pruebas automatizadas.
- Entregar funcionalidades incrementales que respondan a necesidades reales.

### Funcionalidades

| Área | Qué hace |
|---|---|
| Platos y menús | Menús activos de consulta pública; platos visibles para el personal, con filtros y paginación; alta, cambio y baja por la API (administrador). |
| Clientes, empleados y usuarios | Registro público de clientes; gestión según permisos. |
| Acceso | Inicio de sesión con JWT, contraseñas con Argon2id y roles `cliente`, `empleado` y `admin`. |
| Pedidos y pagos | Crear, pagar (simulado), cancelar, reclamar y finalizar. |
| Caja y exportaciones | Cierre de caja y descarga en CSV. |
| Tiempo real | Avisos por WebSocket al personal y al cliente. |

Pantallas en `/web/`: inicio, registro, inicio de sesión, platos (personal), menús (desde donde el cliente pide y paga), gestión de pedidos del personal y cierre de caja. La administración de platos, menús, clientes y empleados se hace por la API (`/docs`).

## 4. Arquitectura del sistema

FastAPI sirve la API REST, el canal WebSocket y la interfaz web estática. Las rutas llaman a repositorios que ejecutan SQL parametrizado contra MySQL. El código vive en `src/restaurante/`. Detalle en [docs/architecture.md](docs/architecture.md).

## 5. Tecnologías

| Área | Decisión |
|---|---|
| Lenguaje | Python 3.11+ |
| API | FastAPI |
| Base de datos | MySQL 8.4 |
| Acceso a datos | `mysql-connector-python` |
| Interfaz | HTML, CSS y JavaScript |
| Entorno local | Docker Compose (opcional) |
| Pruebas | pytest |
| Calidad | Ruff y GitHub Actions |

## 6. Modelo entidad-relación

Nueve tablas: `roles`, `empleados`, `clientes`, `usuarios`, `platos`, `menus`, `pedidos`, `pedido_menu` y `pagos`.

![Diagrama entidad-relación](docs/diseño_Diagrama_ER_versión_final.jpg)

El esquema ejecutable es `database/schema.sql` y los datos de ejemplo, `database/seed.sql`. El modelo editable de MySQL Workbench es `database/restaurante.mwb`.

## 7. Instalación y configuración

```bash
git clone https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado.git
```

```bash
cd F5-Sistema-Gestion-Personalizado
```

Copia `.env.example` a `.env` (`cp .env.example .env`; en PowerShell, `Copy-Item .env.example .env`) y completa:

| Variable | Valor |
|---|---|
| `DB_HOST`, `DB_PORT` | Dónde escucha MySQL (`localhost`, `3306`). |
| `DB_USER`, `DB_PASSWORD` | Usuario de la aplicación. Con Docker no puede ser `root`. |
| `DB_NAME` | `restaurante`. |
| `JWT_SECRET_KEY` | Obligatoria. Se genera con `python -c "import secrets; print(secrets.token_hex(32))"`. |

El archivo `.env` es privado y no se sube al repositorio.

### Opción A: Docker

Solo requiere Docker Desktop. Levanta MySQL con el esquema y los datos de ejemplo, y la aplicación:

```bash
docker compose up --build
```

Más detalles en [docs/docker.md](docs/docker.md).

### Opción B: entorno local

Requiere Python 3.11 o superior y MySQL Server.

```bash
python -m venv .venv
```

Actívalo con `source .venv/bin/activate` (macOS y Linux), `source .venv/Scripts/activate` (Git Bash) o `.\.venv\Scripts\Activate.ps1` (PowerShell) e instala:

```bash
python -m pip install -e ".[dev]"
```

Crea la base ejecutando `database/schema.sql` y `database/seed.sql` en MySQL ([docs/database.md](docs/database.md)) y arranca:

```bash
python -m uvicorn restaurante.main:app --reload
```

### Crear el primer administrador

Los datos de ejemplo no incluyen ninguna cuenta y la API solo permite crear empleados a un administrador. El primero se crea una vez, desde la terminal. Con Docker, con la aplicación levantada:

```bash
docker compose exec app python -c "from getpass import getpass; from restaurante.repositories.empleados import registrar_empleado; print(registrar_empleado(input('Nombre: '), input('Apellido: '), input('Email: '), getpass('Contraseña (15-128 caracteres): '), rol='admin'))"
```

En el entorno local:

```bash
python -c "from getpass import getpass; from restaurante.repositories.empleados import registrar_empleado; print(registrar_empleado(input('Nombre: '), input('Apellido: '), input('Email: '), getpass('Contraseña (15-128 caracteres): '), rol='admin'))"
```

Los clientes se registran solos en `/web/register.html`.

## 8. Ejecución del proyecto

- Interfaz: <http://127.0.0.1:8000/web/>
- Documentación de la API (Swagger): <http://127.0.0.1:8000/docs>

El tiempo real solo admite los orígenes `http://127.0.0.1:8000` y `http://localhost:8000`.

### Registro de actividad

La aplicación escribe en la consola y en `log/app.log`: cada petición (método, ruta, código y duración) y la causa de los errores del servidor. No registra cuerpos, parámetros de consulta ni tokens. El archivo rota al llegar a 1 MB y conserva tres copias. `LOG_LEVEL` y `LOG_DIR` se configuran en `.env`.

Con Docker, el archivo está dentro del contenedor:

```bash
docker compose exec app cat log/app.log
```

## 9. Pruebas y calidad

```bash
python scripts/informe_pruebas.py
```

El informe ejecuta las pruebas unitarias, de integración (contra un MySQL desechable en Docker) y de JavaScript, calcula la cobertura del código Python y da un veredicto. La cobertura mínima es del 90 %.

Las pruebas unitarias se pueden ejecutar sin base de datos:

```bash
python -m pytest -m unit
```

Calidad del código:

```bash
ruff check .
```

```bash
ruff format --check .
```

La CI ejecuta calidad, pruebas JavaScript e integración en cada push y PR hacia `main`, `sprint/1` y `sprint/2`. Más en [docs/testing.md](docs/testing.md).

## 10. Documentación

| Documento | Descripción |
|---|---|
| [docs/README.md](docs/README.md) | Índice y estado de toda la documentación. |
| [docs/architecture.md](docs/architecture.md) | Componentes y límites. |
| [docs/api.md](docs/api.md) | Resumen de la API; el contrato está en `/docs`. |
| [docs/database.md](docs/database.md) | Base de datos y primer administrador. |
| [docs/docker.md](docs/docker.md) | Entorno con Docker Compose. |
| [docs/authentication-frontend.md](docs/authentication-frontend.md) | Sesión y permisos en la interfaz. |
| [docs/WEBSOCKET.md](docs/WEBSOCKET.md) | Avisos en tiempo real. |
| [docs/testing.md](docs/testing.md) | Pruebas. |
| [docs/development-guide.md](docs/development-guide.md) | Guía de desarrollo. |
| [docs/workflow.md](docs/workflow.md) | Ramas y PR. |
| [docs/decisions/](docs/decisions/) | Decisiones técnicas (ADR). |
| [docs/retrospective.md](docs/retrospective.md) | Retrospectiva del equipo. |
| [docs/historias-de-usuario.md](docs/historias-de-usuario.md) | Historias de usuario y criterios de aceptación. |
| [docs/NIVEL_CUMPLIMIENTO.md](docs/NIVEL_CUMPLIMIENTO.md) | Cumplimiento de los niveles del ejercicio. |

## 11. Equipo de desarrollo

| Integrante | GitHub | Responsabilidad |
|---|---|---|
| Yang | [ZhouYangYang1519](https://github.com/ZhouYangYang1519) | Backend |
| Marco | [marcosadhwani](https://github.com/marcosadhwani) | API |
| Ahmed Eltayeb | [ato883](https://github.com/ato883) | Frontend |
| Jose | [josegalindo-aidev](https://github.com/josegalindo-aidev) | Frontend y pruebas |

## 12. Metodología de trabajo

El equipo trabaja con principios ágiles, de forma iterativa e incremental. La planificación y la priorización se gestionan mediante un backlog y un [tablero Kanban compartido](https://github.com/users/josegalindo-aidev/projects/2/views/1).

### Flujo de trabajo

1. Seleccionar una historia de usuario priorizada.
2. Crear una rama de trabajo a partir de la rama del sprint activo (ahora `sprint/2`).
3. Escribir primero la prueba correspondiente (Red).
4. Implementar lo mínimo necesario para superarla (Green).
5. Refactorizar y mantener las pruebas en verde.
6. Ejecutar las pruebas y las comprobaciones de calidad.
7. Abrir una Pull Request (PR).
8. Obtener revisión y superar las comprobaciones de integración continua.
9. Integrar en la rama del sprint; la promoción a `main` se revisa aparte.

### Convención de ramas

Se utilizan los siguientes prefijos:

- `feature/<issue>-<descripcion>`: nuevas funcionalidades.
- `fix/<issue>-<descripcion>`: correcciones.
- `test/<issue>-<descripcion>`: pruebas.
- `docs/<issue>-<descripcion>`: documentación.

Los nombres usan minúsculas, números y guiones, evitando espacios y caracteres especiales.

### Convención de commits

Se utiliza *Conventional Commits*:

- `feat:` nuevas funcionalidades.
- `fix:` correcciones.
- `test:` incorporación o modificación de pruebas.
- `docs:` documentación.
- `refactor:` mejoras internas sin cambios funcionales.
- `chore:` tareas de mantenimiento y configuración.

### Principios de trabajo

- Priorizar las historias de usuario y los requisitos acordados.
- Mantener el alcance funcional bajo control.
- Evitar complejidad innecesaria y funcionalidades sin valor claro.
- Favorecer la colaboración y la revisión de código.
- Mantener la calidad mediante TDD y automatización.
- Registrar las decisiones técnicas relevantes.

## 13. Roadmap y estado del proyecto

| Fase | Estado |
|---|---|
| 1. Preparación y definición | Completada |
| 2. Diseño de arquitectura y datos | Completada |
| 3. Desarrollo | Completado el alcance descrito en «Funcionalidades» |
| 4. Integración y validación | Completada: pruebas unitarias y de integración en CI |
| 5. Entrega | Completada |

Cumplimiento del enunciado: nivel Medio completo; en el Esencial falta hacer público el tablero y en el Avanzado, la caché. Detalle en [docs/NIVEL_CUMPLIMIENTO.md](docs/NIVEL_CUMPLIMIENTO.md).

### Pendiente para próximas iteraciones

- Pantallas de cliente (carrito, historial, perfil y método de pago), de personal (detalle e historial de pedidos) y de administración ([#43](https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado/issues/43)).
- Caché de respuestas ([#42](https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado/issues/42)).
- Despliegue en la nube e integración con servicios externos.

---

**Proyecto desarrollado en el contexto del Bootcamp Factoria F5.**
