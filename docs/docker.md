# Entorno local con Docker Compose

Requisito: Docker Desktop abierto. No hace falta instalar MySQL.

| Servicio | Contenido | Puerto local |
|---|---|---|
| `db` | MySQL 8.4 con `schema.sql` y `seed.sql` | 3306 |
| `app` | FastAPI, que sirve la API y el frontend (`/web/`) | 8000 |
| `db-test` | MySQL 8.4 desechable para pruebas; solo arranca si se pide | 3307 |

## Configuración

Copia `.env.example` a `.env` y completa `DB_PASSWORD` y `JWT_SECRET_KEY`.
`DB_USER` no puede ser `root`. `DB_NAME` debe ser `restaurante`.

## Todo en Docker

```bash
docker compose up --build
```

Interfaz: <http://127.0.0.1:8000/web/>. API: <http://127.0.0.1:8000/docs>.

Tras cambiar código, vuelve a ejecutar el comando con `--build`.

## Solo MySQL (programar con `.venv`)

```bash
docker compose up -d db
```

## Pruebas de integración

Las pruebas de `tests/integration/flows/` **vacían todas las tablas**, así que usan su propia
base, `db-test`, separada de la de desarrollo y sin datos persistentes.

```bash
docker compose up -d --wait db-test
```

```bash
DB_HOST=127.0.0.1 DB_PORT=3307 DB_USER=root DB_PASSWORD=solo-para-pruebas DB_NAME=restaurante PRUEBAS_BD_DESECHABLE=1 .venv/bin/python scripts/informe_pruebas.py --bd entorno
```

Las variables solo valen para ese comando. No las guardes en `.env` ni cambies el puerto
por el de la base de desarrollo. Al terminar, elimina la base de pruebas:

```bash
docker compose rm -sfv db-test
```

Si el puerto 3307 está ocupado, define `DB_TEST_PORT` en `.env` y usa ese valor en `DB_PORT`
dentro del comando anterior. `scripts/informe_pruebas.py` sin `--bd` crea su propia base
temporal y no necesita Compose.

Si ejecutas `pytest -m integration` contra la base de desarrollo, las pruebas que borran
datos se omiten.

## Parar y reiniciar

`docker compose down` detiene los servicios y conserva los datos.

Los scripts SQL solo se ejecutan con la base vacía. Para recargarlos hay que borrar
los datos locales con `docker compose down -v`.

Si el puerto 3306 está ocupado, cambia `DB_PORT` en `.env` (por ejemplo, 3307).
