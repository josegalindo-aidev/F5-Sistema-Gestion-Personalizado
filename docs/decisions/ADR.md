
# Architecture Decision Records

Registrar decisiones técnicas relevantes con contexto, opciones, decisión, consecuencias, estado y fecha. No borrar decisiones anteriores; crear un nuevo ADR si cambia una decisión.

---

# ADR-0001: Selección del stack tecnológico

- Estado: Aceptado en el proyecto; fecha y decisores originales por confirmar por el equipo.
- Fecha de registro: pendiente de confirmar (no inventar la fecha de la decisión).
- Decisores: equipo.

## Contexto

El proyecto necesita una API REST, persistencia SQL compartida en estructura y ejecución local por integrante, y documentación OpenAPI. La implementación actual de `sprint/2` utiliza FastAPI, MySQL y SQL directo.

## Opciones consideradas en la propuesta inicial

1. FastAPI + PostgreSQL + SQLAlchemy + Alembic.
2. Flask + MySQL + SQLAlchemy + Alembic.
3. Django REST Framework + PostgreSQL.

## Decisión implementada

FastAPI + MySQL + `mysql-connector-python`, SQL parametrizado desde repositorios y DDL/seed versionados en `database/`. La API publica OpenAPI. No se adoptan actualmente SQLAlchemy ni Alembic.

## Consecuencias

- El equipo debe mantener compatibilidad de `schema.sql` y `seed.sql` y acordar migraciones SQL incrementales cuando cambie el esquema.
- Las pruebas de integración que usan MySQL requieren una instancia local preparada.
- Incorporar un ORM, migrador o cambiar de motor requiere una nueva decisión, actualización de dependencias y migración documentada.

El equipo debe confirmar la fecha y las personas que aprobaron originalmente el stack y completar esos datos sin alterar la decisión vigente.
