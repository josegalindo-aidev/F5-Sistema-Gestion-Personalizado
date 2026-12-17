# Base de datos local

Cada integrante ejecuta su instancia de MySQL. El repositorio comparte DDL y datos de referencia, no una instancia, cuentas locales ni contraseñas.

## Fuentes de referencia

- `database/schema.sql`: crea el esquema `restaurante` en `utf8mb4` y sus nueve tablas: `roles`, `empleados`, `clientes`, `usuarios`, `platos`, `menus`, `pedidos`, `pedido_menu` y `pagos`.
- `database/seed.sql`: carga roles, platos y menús de referencia; usa `ON DUPLICATE KEY UPDATE` para evitar duplicar esos registros.
- `database/restaurante.mwb`: modelo editable de MySQL Workbench.
- Los diagramas exportados de `docs/` son material visual; el SQL es la referencia ejecutable.
- `.env.example`: nombres de variables requeridas con valores de ejemplo; cada desarrollador configura su propio `.env`.

## Instalación inicial

1. Instala y arranca MySQL Server.
2. Desde el cliente MySQL, ejecuta `SOURCE database/schema.sql;` y luego `SOURCE database/seed.sql;` (ajusta la ruta al directorio del repositorio).
3. Copia `.env.example` a `.env` y configura host, puerto, usuario, contraseña y base `restaurante`.
4. Comprueba conexión y ejecuta la aplicación según el `README.md`.

No subas `.env`, contraseñas ni volcados de bases personales. `CREATE ... IF NOT EXISTS` no transforma tablas ya existentes: al cambiar el esquema, instalar de nuevo no equivale a migrar una base previa. Revisa los scripts antes de repetirlos en una base con datos de trabajo; el seed solo protege las claves duplicadas de sus datos de referencia.

## Primer administrador

El seed crea los roles, pero ninguna cuenta. Tras instalar la base, crea el primer administrador desde la raíz del proyecto, con el entorno virtual activado y `.env` configurado:

```bash
python -c "from getpass import getpass; from restaurante.repositories.empleados import registrar_empleado; print(registrar_empleado(input('Nombre: '), input('Apellido: '), input('Email: '), getpass('Contraseña (15-128 caracteres): '), rol='admin'))"
```

Con Docker Compose, antepón `docker compose exec app`. La contraseña se pide sin mostrarse y se guarda cifrada con Argon2id. El resto de empleados y administradores los crea un administrador con `POST /empleados`.

## Evolución del esquema

El proyecto utiliza SQL directo y aún no aplica Alembic ni SQLAlchemy. Para cambios compatibles con las instalaciones existentes, acuerden y versionen migraciones SQL incrementales con instrucciones de aplicación. Adoptar Alembic requeriría decidir también el uso de SQLAlchemy y actualizar la arquitectura; no forma parte del flujo actual.
