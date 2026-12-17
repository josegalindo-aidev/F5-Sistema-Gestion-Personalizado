"""Registro de las peticiones HTTP y de los errores del servidor.

No se registran cuerpos, cabeceras ni parámetros de consulta: pueden contener
contraseñas, tokens o datos personales.
"""

import logging
import time
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


def registrar_peticiones(app: FastAPI) -> None:
    """Añade a la aplicación el registro de peticiones y errores."""

    @app.middleware("http")
    async def registrar_peticion(request: Request, call_next):
        inicio = time.perf_counter()
        ruta = quote(request.url.path)
        try:
            respuesta = await call_next(request)
        except Exception:
            logger.exception("Error no controlado en %s %s", request.method, ruta)
            raise

        if respuesta.status_code >= 500:
            nivel = logging.ERROR
        elif respuesta.status_code >= 400:
            nivel = logging.WARNING
        else:
            nivel = logging.INFO
        duracion = (time.perf_counter() - inicio) * 1000
        logger.log(
            nivel,
            "%s %s -> %s (%.0f ms)",
            request.method,
            ruta,
            respuesta.status_code,
            duracion,
        )
        return respuesta

    @app.exception_handler(HTTPException)
    async def registrar_error_http(request: Request, error: HTTPException):
        # Las rutas convierten los fallos internos en un 500 genérico: aquí se guarda la causa.
        if error.status_code >= 500:
            logger.error(
                "Error %s en %s %s",
                error.status_code,
                request.method,
                quote(request.url.path),
                exc_info=error.__cause__ or error.__context__,
            )
        return await http_exception_handler(request, error)
