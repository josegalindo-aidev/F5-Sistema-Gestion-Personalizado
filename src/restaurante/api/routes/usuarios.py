"""Consultas administrativas de usuarios y roles."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from restaurante.api.dependencies import require_roles
from restaurante.core.exceptions import DatabaseError, NotFoundError, ValidationError
from restaurante.repositories import ver_roles, ver_usuario, ver_usuarios

router = APIRouter(tags=["Usuarios"])
Admin = Annotated[dict, Depends(require_roles("admin"))]


class UsuarioRespuesta(BaseModel):
    usuario_id: int
    email: str
    rol: str
    cliente_id: int | None = None
    empleado_id: int | None = None


class UsuariosLista(BaseModel):
    total: int
    limit: int
    offset: int
    datos: list[UsuarioRespuesta]


@router.get("/usuarios", response_model=UsuariosLista, summary="Listar usuarios")
def listar_usuarios(
    _: Admin,
    email: str | None = None,
    rol: str | None = None,
    limit: int = 10,
    offset: int = 0,
):
    try:
        return ver_usuarios(email=email, rol=rol, limit=limit, offset=offset)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.get(
    "/usuarios/{usuario_id}", response_model=UsuarioRespuesta, summary="Consultar un usuario"
)
def obtener_usuario(usuario_id: int, _: Admin):
    try:
        return ver_usuario(usuario_id)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.get("/roles", summary="Listar roles")
def listar_roles(_: Admin):
    try:
        return ver_roles()
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error
