# Arquitectura actual

## Stack acordado

- FastAPI expone la API HTTP.
- MySQL es la base de datos. Cada persona trabaja con su instancia local.
- `mysql-connector-python` ejecuta SQL parametrizado desde los repositorios.
- `src/restaurante/web/` contiene la interfaz estatica servida por FastAPI.

## Estructura que existe hoy

| Ruta | Responsabilidad actual |
|---|---|
| `src/restaurante/main.py` | Crea la aplicacion FastAPI, registra rutas y sirve la web. |
| `src/restaurante/api/routes/` | Traduce solicitudes HTTP a llamadas del backend y respuestas. |
| `src/restaurante/core/` | Configuracion y excepciones compartidas. |
| `src/restaurante/database/connection.py` | Abre conexiones MySQL usando `.env`. |
| `src/restaurante/repositories/` | Consultas SQL y operaciones CRUD por entidad. |
| `src/restaurante/web/` | HTML, CSS y JavaScript del cliente. |
| `database/` | Esquema y datos de ejemplo versionados. |

Actualmente los repositorios agrupan acceso SQL y parte de las reglas de negocio. Esa organizacion es suficiente para el ejercicio actual; si una historia necesita separar casos de uso o entidades de dominio, hacerlo en esa PR con pruebas y sin mantener carpetas vacias por anticipado.

## Direccion de dependencias

Las rutas pueden depender de repositorios y excepciones. Los repositorios dependen de la conexion y del esquema MySQL. La capa de repositorio no debe importar FastAPI; los errores tecnicos de base de datos se traducen a errores de aplicacion/API en la frontera HTTP.
