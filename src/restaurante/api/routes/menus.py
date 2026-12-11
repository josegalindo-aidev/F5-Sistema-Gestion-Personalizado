"""Endpoints para consultar los menús del restaurante."""

from fastapi import APIRouter, HTTPException

from restaurante.core.exceptions import DatabaseError, NotFoundError, ValidationError
from restaurante.repositories import ver_menu, ver_menus

router = APIRouter(prefix="/menus", tags=["Menús"])


@router.get(
    "",
    summary="Listar menús",
    responses={
        400: {"description": "Parámetros de consulta no válidos"},
        422: {"description": "El catálogo público solo permite menús activos"},
        500: {"description": "Error interno de base de datos"},
    },
)
def listar_menus(menu_activo: int | None = None, limit: int = 10, offset: int = 0):
    """Consulta solo menús activos, con paginación."""

    if menu_activo not in (None, 1):
        raise HTTPException(
            status_code=422,
            detail="El catálogo público solo permite consultar menús activos.",
        )

    try:
        return ver_menus(menu_activo=1, limit=limit, offset=offset)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos.",
        ) from error


@router.get(
    "/{menu_id}",
    summary="Consultar un menú por su ID",
    responses={
        400: {"description": "Identificador de menú no válido"},
        404: {"description": "Menú no encontrado"},
        500: {"description": "Error interno de base de datos"},
    },
)
def obtener_menu(menu_id: int):
    """Consulta un menú activo y la información de sus cuatro platos."""
    try:
        menu = ver_menu(menu_id)
        if menu["menu_activo"] != 1:
            raise NotFoundError("Menú no encontrado.")
        return menu
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error
