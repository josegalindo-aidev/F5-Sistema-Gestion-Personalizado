"""Endpoints para consultar los menús del restaurante."""

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, ConfigDict, StrictInt

from restaurante.api.dependencies import get_current_user, require_roles
from restaurante.core.exceptions import ConflictError, DatabaseError, NotFoundError, ValidationError
from restaurante.repositories import actualizar_menu, crear_menu, ver_menu, ver_menus

router = APIRouter(prefix="/menus", tags=["Menús"])
oauth2_opcional = OAuth2PasswordBearer(
    tokenUrl="auth/login", auto_error=False, scheme_name="MenuAccesoOpcional"
)


def usuario_opcional(token: Annotated[str | None, Depends(oauth2_opcional)]) -> dict | None:
    """Admite visitantes; si se presenta un token, comprueba la identidad."""
    return get_current_user(token) if token is not None else None


class MenuCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre_menu: str
    entrante: StrictInt
    principal: StrictInt
    postre: StrictInt
    bebida: StrictInt
    menu_precio: Decimal
    menu_activo: StrictInt = 0


class MenuActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre_menu: str | None = None
    entrante: StrictInt | None = None
    principal: StrictInt | None = None
    postre: StrictInt | None = None
    bebida: StrictInt | None = None
    menu_precio: Decimal | None = None
    menu_activo: StrictInt | None = None


@router.get(
    "",
    summary="Listar menús",
    openapi_extra={"security": [{}]},
    responses={
        400: {"description": "Parámetros de consulta no válidos"},
        401: {"description": "Token no válido"},
        403: {"description": "Solo el personal puede consultar menús inactivos"},
        500: {"description": "Error interno de base de datos"},
    },
)
def listar_menus(
    usuario: Annotated[dict | None, Depends(usuario_opcional)],
    menu_activo: int | None = None,
    limit: int = 10,
    offset: int = 0,
):
    """Lista menús activos; el personal también puede solicitar los inactivos."""
    try:
        if usuario is None or usuario["rol"] == "cliente":
            if menu_activo not in (None, 1):
                raise HTTPException(status_code=403, detail="Solo puedes consultar menús activos.")
        if menu_activo is None:
            menu_activo = 1
        return ver_menus(menu_activo=menu_activo, limit=limit, offset=offset)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.get(
    "/{menu_id}",
    summary="Consultar un menú por su ID",
    openapi_extra={"security": [{}]},
    responses={
        400: {"description": "Identificador de menú no válido"},
        401: {"description": "Token no válido"},
        403: {"description": "Permisos insuficientes"},
        404: {"description": "Menú no encontrado"},
        500: {"description": "Error interno de base de datos"},
    },
)
def obtener_menu(
    menu_id: int,
    usuario: Annotated[dict | None, Depends(usuario_opcional)],
):
    """Consulta un menú concreto y la información de sus cuatro platos."""
    try:
        menu = ver_menu(menu_id)
        if (usuario is None or usuario["rol"] == "cliente") and menu["menu_activo"] != 1:
            raise HTTPException(status_code=404, detail="Menú no encontrado.")
        return menu
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.post(
    "",
    status_code=201,
    summary="Crear un menú",
    responses={
        400: {"description": "Datos de menú no válidos"},
        401: {"description": "Autenticación requerida o no válida"},
        403: {"description": "Se requiere el rol de administrador"},
        404: {"description": "Plato no encontrado"},
        409: {"description": "Plato no disponible"},
        500: {"description": "Error interno de base de datos"},
    },
)
def crear_nuevo_menu(menu: MenuCrear, _: Annotated[dict, Depends(require_roles("admin"))]):
    """Crea un menú para su gestión por el administrador."""
    try:
        return crear_menu(**menu.model_dump())
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.patch(
    "/{menu_id}",
    summary="Actualizar parcialmente un menú",
    responses={
        400: {"description": "Datos de menú no válidos"},
        401: {"description": "Autenticación requerida o no válida"},
        403: {"description": "Se requiere el rol de administrador"},
        404: {"description": "Menú o plato no encontrado"},
        409: {"description": "Conflicto con pedidos o disponibilidad"},
        500: {"description": "Error interno de base de datos"},
    },
)
def modificar_menu(
    menu_id: int,
    menu: MenuActualizar,
    _: Annotated[dict, Depends(require_roles("admin"))],
):
    """Modifica los campos indicados de un menú."""
    try:
        return actualizar_menu(menu_id=menu_id, **menu.model_dump(exclude_none=True))
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.delete(
    "/{menu_id}",
    summary="Retirar un menú de la venta",
    responses={
        400: {"description": "Identificador de menú no válido"},
        401: {"description": "Autenticación requerida o no válida"},
        403: {"description": "Se requiere el rol de administrador"},
        404: {"description": "Menú no encontrado"},
        409: {"description": "Conflicto al actualizar el menú"},
        500: {"description": "Error interno de base de datos"},
    },
)
def retirar_menu(menu_id: int, _: Annotated[dict, Depends(require_roles("admin"))]):
    """Desactiva el menú sin eliminarlo ni alterar sus platos o pedidos históricos."""
    try:
        return actualizar_menu(menu_id=menu_id, menu_activo=0)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error
