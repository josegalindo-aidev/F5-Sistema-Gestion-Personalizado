"""Respuestas de validación que no reflejan datos sensibles enviados por el cliente."""

from collections.abc import Callable

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.routing import APIRoute


class RutaConValidacionSegura(APIRoute):
    """Elimina los valores recibidos de los errores 422 de rutas con contraseñas."""

    def get_route_handler(self) -> Callable:
        original = super().get_route_handler()

        async def handler(request: Request) -> Response:
            try:
                return await original(request)
            except RequestValidationError as error:
                detalles = [
                    {clave: dato[clave] for clave in ("type", "loc", "msg") if clave in dato}
                    for dato in error.errors()
                ]
                return JSONResponse(status_code=422, content={"detail": detalles})

        return handler
