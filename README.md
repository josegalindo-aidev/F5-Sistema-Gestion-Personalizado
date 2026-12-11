
# 🚀 Sistema de Gestión Personalizado

**Solución de software para digitalizar y optimizar la gestión de pequeños y medianos negocios.**
Las indicaciones del ejercicio se encuentran bajo el siguiente enlace
https://github.com/Factoria-F5-madrid/IA-Project-CRUD

![Estado](https://img.shields.io/badge/Estado-En%20desarrollo-yellow)
![Metodología](https://img.shields.io/badge/Metodología-TDD%20%7C%20Agile-green)

Stack acordado: Python, FastAPI y MySQL. Cada integrante ejecuta MySQL en local; el repositorio comparte el esquema y datos de ejemplo, nunca credenciales.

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

Sistema de Gestión Personalizado es un proyecto de desarrollo de software orientado a facilitar la digitalización y gestión de pequeños y medianos negocios.

El objetivo es construir una aplicación que permita centralizar información, organizar procesos de negocio y mejorar la eficiencia de las operaciones mediante una solución tecnológica adaptada a los requisitos que se definan con el equipo.

El proyecto se desarrollará aplicando buenas prácticas de ingeniería de software, una arquitectura mantenible, pruebas automatizadas y una metodología de trabajo ágil.

## 2. Problema que resuelve

Muchos pequeños y medianos negocios gestionan sus operaciones mediante herramientas dispersas, hojas de cálculo o procedimientos manuales. Esto puede provocar:

- Información duplicada o desactualizada.
- Dificultades para mantener la trazabilidad de los datos.
- Procesos manuales susceptibles de errores.
- Falta de centralización de la información.
- Dificultades para consultar y gestionar los datos del negocio.

El proyecto pretende abordar estas necesidades mediante una solución centralizada. El alcance concreto se establecerá a partir de los requisitos y las historias de usuario acordadas.

## 3. Objetivos y funcionalidades

### Objetivos principales

- Centralizar la información relevante para el negocio.
- Digitalizar los procesos de gestión que se prioricen.
- Facilitar el acceso, consulta y mantenimiento de los datos.
- Construir una solución modular y mantenible.
- Garantizar la calidad mediante pruebas automatizadas.
- Entregar funcionalidades incrementales que respondan a necesidades reales.

### Funcionalidades

El alcance del sprint se concreta en sus historias de usuario. El sistema gestiona platos, menus, clientes, empleados, usuarios, pedidos y pagos.

## 4. Arquitectura del sistema

El proyecto usa FastAPI, MySQL y SQL parametrizado con `mysql-connector-python`. El codigo vive en `src/restaurante/` y se organiza en rutas API, configuracion y excepciones comunes, conexion a la base de datos, repositorios CRUD e interfaz web estatica. Las capas adicionales se crearan cuando una funcionalidad las necesite.

## 5. Tecnologias

| Area | Decision |
|---|---|
| Lenguaje | Python 3.11+ |
| API | FastAPI |
| Base de datos | MySQL local por integrante |
| Acceso a datos | `mysql-connector-python` |
| Esquema y datos de ejemplo | `database/schema.sql` y `database/seed.sql` |
| Pruebas | pytest |
| Calidad | Ruff y GitHub Actions |

## 6. Modelo entidad-relacion

El esquema fisico esta en `database/schema.sql`; los datos iniciales, en `database/seed.sql`. El repositorio incluye el modelo editable de MySQL Workbench y diagramas en `docs/`. Consulta `docs/database.md` para crear la base local.
## 7. Instalación y configuración

### Requisitos previos

- Git.
- Python 3.11 o superior (entorno validado con Python 3.13).
- MySQL Server.
- MySQL Workbench (opcional).

### Clonar el repositorio

```bash
git clone https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado.git
cd F5-Sistema-Gestion-Personalizado
```

### Crear el entorno virtual

```bash
python -m venv .venv
```

Activación en Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activación en Git Bash (Windows):

```bash
source .venv/Scripts/activate
```

### Instalar el proyecto y sus dependencias

```bash
python -m pip install -e ".[dev]"
```

La instalación en modo editable permite importar los módulos del paquete `restaurante` sin configurar manualmente `PYTHONPATH`.

Las dependencias también se encuentran documentadas en `requirements.txt`.

### Configurar las variables de entorno

En Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

En Git Bash:

```bash
cp .env.example .env
```

Completar el archivo `.env` con las credenciales locales de MySQL:

- `DB_HOST`
- `DB_PORT`
- `DB_USER`
- `DB_PASSWORD`
- `DB_NAME`

El archivo `.env` es privado y no debe subirse al repositorio.

### Inicializar la base de datos

Para una instalación nueva, revisar y ejecutar los siguientes scripts en MySQL:

1. `database/schema.sql`
2. `database/seed.sql`

Si la base de datos ya existe y contiene datos, no volver a ejecutar los scripts sin comprobar previamente sus efectos y realizar una copia de seguridad.

Con `.env` configurado, comprobar la conexion:

```bash
python -c "from restaurante.database.connection import get_connection; c = get_connection(); print('MySQL OK'); c.close()"
```

## 8. Ejecución del proyecto

### Ejecución y comprobación del Backend

La API FastAPI sirve los endpoints y la interfaz web desde el mismo servidor.

Desde la raíz del proyecto, con el entorno virtual activado:

```bash
python
```

Ejemplo de uso:

```python
from restaurante.repositories import (
    ver_platos,
    ver_menus,
    ver_clientes,
    ver_empleados,
    ver_pedidos,
    ver_pagos,
)

print(ver_platos())
print(ver_menus())
print(ver_clientes())
print(ver_empleados())
print(ver_pedidos())
print(ver_pagos())
```

### Módulos disponibles

| Módulo | Responsabilidad |
|---|---|
| `core/config.py` | Configuración centralizada. |
| `core/exceptions.py` | Excepciones personalizadas. |
| `core/authentication.py` | Autenticación y gestión de contraseñas mediante Argon2. |
| `database/connection.py` | Conexión con MySQL. |
| `repositories/platos.py` | Gestión de platos. |
| `repositories/menus.py` | Gestión de menús. |
| `repositories/clientes.py` | Gestión de clientes. |
| `repositories/empleados.py` | Gestión de empleados. |
| `repositories/usuarios.py` | Gestión de usuarios. |
| `repositories/pedidos.py` | Gestión de pedidos. |
| `repositories/pagos.py` | Gestión de pagos. |
| `repositories/caja.py` | Cierre de caja. |
| `repositories/exportacion.py` | Exportación de datos. |

### Estado de validacion de esta preparacion

- pytest: 1 prueba pasa; el proyecto aun no tiene pruebas API o repositorio.
- Ruff lint y formato: pasan localmente.
- La conexion a MySQL y el arranque en una instalacion limpia deben comprobarse con una instancia local siguiendo `docs/database.md`.
- Esta preparacion no ejecuta operaciones CRUD contra una base MySQL.
### Iniciar la API

```bash
python -m uvicorn restaurante.main:app --reload
```

Documentacion: `http://127.0.0.1:8000/docs`; interfaz: `http://127.0.0.1:8000/web/`.

## 9. Pruebas y calidad

Ciclo de trabajo recomendado: Red, Green, Refactor. Ejecuta `pytest`, `ruff check .` y `ruff format --check .`. La CI ejecuta estas comprobaciones en cada PR hacia `main`.
## 10. Documentación

La documentación técnica y funcional se organizará en el directorio `docs/`.

| Documento | Descripción |
|---|---|
| `docs/architecture.md` | Arquitectura y organización de componentes. |
| `docs/database.md` | Modelo de datos y persistencia. |
| `docs/api.md` | Contratos e interfaces de la API, si aplica. |
| `docs/development-guide.md` | Preparación del entorno y guía de desarrollo. |
| `docs/testing.md` | Estrategia de pruebas y TDD. |
| `docs/workflow.md` | Flujo de trabajo y colaboración. |
| `docs/retrospective.md` | Aprendizajes y mejoras del equipo. |
| `docs/decisions/` | Registro de decisiones técnicas y arquitectónicas (ADR). |

Los documentos se irán completando conforme se tomen decisiones y avance el desarrollo.

## 11. Equipo de desarrollo

| Integrante | GitHub | Responsabilidad |
|---|---|---|
| Yang | [ZhouYangYang1519](https://github.com/ZhouYangYang1519) | Pendiente |
| Marco | [marcosadhwani](https://github.com/marcosadhwani) | Pendiente |
| Integrante 3 | Pendiente | Pendiente |
| Jose | [josegalindo-aidev](https://github.com/josegalindo-aidev) | Pendiente |

Las responsabilidades se definirán de forma colaborativa y podrán evolucionar durante el proyecto.

## 12. Metodología de trabajo

El equipo trabajará siguiendo principios ágiles, con un enfoque iterativo e incremental. La planificación y priorización se gestionarán mediante un backlog y un tablero de trabajo compartido.

### Flujo de trabajo propuesto

1. Seleccionar una historia de usuario priorizada.
2. Crear una rama de trabajo a partir de la rama principal.
3. Escribir primero la prueba correspondiente (Red).
4. Implementar lo mínimo necesario para superarla (Green).
5. Refactorizar y mantener las pruebas en verde.
6. Ejecutar las pruebas y las comprobaciones de calidad.
7. Abrir una Pull Request (PR).
8. Obtener revisión y superar las comprobaciones de integración continua, cuando estén configuradas.
9. Integrar los cambios en la rama principal.

### Convención de ramas

Se propone utilizar los siguientes prefijos:

- `feature/<issue>-<descripcion>`: nuevas funcionalidades.
- `fix/<issue>-<descripcion>`: correcciones.
- `test/<issue>-<descripcion>`: pruebas.
- `docs/<issue>-<descripcion>`: documentación.

Los nombres deberán utilizar minúsculas, números y guiones, evitando espacios y caracteres especiales.

### Convención de commits

Se propone utilizar *Conventional Commits:*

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

El desarrollo se organizará de forma incremental, priorizando la entrega de funcionalidades que aporten valor al usuario.

| Fase | Objetivo | Estado |
|---|---|---|
| 1. Preparación | Repositorio, estructura inicial y organización del equipo. | En curso |
| 2. Definición | Requisitos, alcance y selección tecnológica. | Pendiente |
| 3. Diseño | Arquitectura y modelo de datos. | Pendiente |
| 4. Desarrollo | Implementación de funcionalidades priorizadas mediante TDD. | Pendiente |
| 5. Integración y validación | Integración de módulos y pruebas de conjunto. | Pendiente |
| 6. Entrega | Documentación, validación y demostración del producto. | Pendiente |

El estado de las fases y funcionalidades se actualizará conforme avance el trabajo.

---

**Proyecto desarrollado en el contexto del Bootcamp Factoria F5.**
