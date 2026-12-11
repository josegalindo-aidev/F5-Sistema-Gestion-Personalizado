# Base de datos local

Cada integrante ejecuta su propia instancia local de MySQL. El repositorio comparte la definicion del esquema y los datos de ejemplo; no comparte una instancia, usuarios ni contrasenas.

## Archivos versionados

- `database/schema.sql`: crea el esquema `restaurante` y sus tablas, claves e indices.
- `database/seed.sql`: carga roles y datos iniciales de platos y menus.
- `database/restaurante.mwb` y los diagramas de `docs/`: fuentes visuales del modelo.
- `.env.example`: nombres de variables requeridas, con valores de ejemplo no secretos.

## Preparacion inicial

1. Instalar y arrancar MySQL Server local.
2. Desde el cliente MySQL, ejecutar primero `SOURCE database/schema.sql;` y luego `SOURCE database/seed.sql;`.
3. Copiar `.env.example` a `.env` y completar host, puerto, usuario, contrasena y nombre de base de datos locales.
4. No versionar `.env` ni incluir credenciales en SQL, issues o PR.

Los scripts estan pensados para una instalacion nueva y usan `CREATE ... IF NOT EXISTS` e inserciones idempotentes para algunos datos de referencia. Revisar sus efectos antes de repetirlos sobre una base con informacion de trabajo.

## Cambios futuros

Por ahora, `schema.sql` es la referencia compartida del esquema inicial. Cuando el equipo necesite actualizar bases ya instaladas sin recrearlas, debe acordar y versionar migraciones incrementales. Alembic es una herramienta para generar y aplicar esos cambios cuando se trabaja con SQLAlchemy; no es necesario incorporarlo mientras el proyecto use SQL directo y el equipo no lo haya acordado.
