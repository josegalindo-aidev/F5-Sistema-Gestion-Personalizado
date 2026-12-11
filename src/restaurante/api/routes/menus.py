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
        500: {"description": "Error interno de base de datos"},
    },
)
def listar_menus(menu_activo: int | None = None, limit: int = 10, offset: int = 0):
    """Consulta los menús con sus platos, con filtro y paginación opcionales."""
    try:
        return ver_menus(menu_activo=menu_activo, limit=limit, offset=offset)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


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
    """Consulta un menú concreto y la información de sus cuatro platos."""
    try:
        return ver_menu(menu_id)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error
