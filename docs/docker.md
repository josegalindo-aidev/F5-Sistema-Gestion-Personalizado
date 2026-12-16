# Entorno local con Docker Compose

Requisito: Docker Desktop abierto. No hace falta instalar MySQL.

| Servicio | Contenido | Puerto local |
|---|---|---|
| `db` | MySQL 8.4 con `schema.sql` y `seed.sql` | 3306 |
| `app` | FastAPI, que sirve la API y el frontend (`/web/`) | 8000 |

## Configuración

Copia `.env.example` a `.env` y completa `DB_PASSWORD` y `JWT_SECRET_KEY`.
`DB_USER` no puede ser `root`. `DB_NAME` debe ser `restaurante`.

## Todo en Docker

```bash
docker compose up --build
```

Interfaz: <http://127.0.0.1:8000/web/>. API: <http://127.0.0.1:8000/docs>.

Tras cambiar código, vuelve a ejecutar el comando con `--build`.

## Solo MySQL (programar y probar con `.venv`)

```bash
docker compose up -d db
```

```bash
.venv/bin/pytest -m integration
```

## Parar y reiniciar

`docker compose down` detiene los servicios y conserva los datos.

Los scripts SQL solo se ejecutan con la base vacía. Para recargarlos hay que borrar
los datos locales con `docker compose down -v`.

Si el puerto 3306 está ocupado, cambia `DB_PORT` en `.env` (por ejemplo, 3307).
