"""Endpoints para el registro de clientes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, SecretStr

from restaurante.api.dependencies import require_roles
from restaurante.api.safe_validation import RutaConValidacionSegura
from restaurante.core.exceptions import ConflictError, DatabaseError, NotFoundError, ValidationError
from restaurante.repositories import (
    actualizar_cliente,
    eliminar_cliente,
    registrar_cliente,
    ver_cliente,
    ver_clientes,
)

router = APIRouter(prefix="/clientes", tags=["Clientes"], route_class=RutaConValidacionSegura)


class ClienteRegistro(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str
    apellido: str
    email: str
    password: SecretStr
    telefono: str | None = None


class ClienteRegistrado(BaseModel):
    cliente_id: int
    nombre: str
    apellido: str
    email: str
    telefono: str | None = None


class ClienteActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str | None = None
    apellido: str | None = None
    email: str | None = None
    telefono: str | None = None


class ClientesLista(BaseModel):
    total: int
    limit: int
    offset: int
    datos: list[ClienteRegistrado]


def comprobar_acceso_cliente(usuario: dict, cliente_id: int) -> None:
    """Permite al administrador o al cliente titular acceder al perfil."""
    if usuario["rol"] != "admin" and usuario["cliente_id"] != cliente_id:
        raise HTTPException(status_code=403, detail="No tienes acceso a este cliente.")


@router.get("", response_model=ClientesLista, summary="Listar clientes")
def listar_clientes(
    _: Annotated[dict, Depends(require_roles("admin"))],
    nombre: str | None = None,
    apellido: str | None = None,
    limit: int = 10,
    offset: int = 0,
):
    try:
        return ver_clientes(nombre=nombre, apellido=apellido, limit=limit, offset=offset)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.post(
    "",
    status_code=201,
    response_model=ClienteRegistrado,
    summary="Registrar un cliente",
    responses={
        400: {"description": "Datos de registro no válidos"},
        409: {"description": "Correo electrónico ya registrado"},
        500: {"description": "Error interno de base de datos"},
    },
)
def crear_cliente(cliente: ClienteRegistro):
    """Registra un cliente y crea su cuenta con el rol asignado por el backend."""
    try:
        return registrar_cliente(
            nombre=cliente.nombre,
            apellido=cliente.apellido,
            email=cliente.email,
            password=cliente.password.get_secret_value(),
            telefono=cliente.telefono,
        )
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.get("/{cliente_id}", response_model=ClienteRegistrado, summary="Consultar un cliente")
def obtener_cliente(
    cliente_id: int,
    usuario: Annotated[dict, Depends(require_roles("cliente", "admin"))],
):
    comprobar_acceso_cliente(usuario, cliente_id)
    try:
        return ver_cliente(cliente_id)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.patch("/{cliente_id}", response_model=ClienteRegistrado, summary="Actualizar un cliente")
def modificar_cliente(
    cliente_id: int,
    cliente: ClienteActualizar,
    usuario: Annotated[dict, Depends(require_roles("cliente", "admin"))],
):
    comprobar_acceso_cliente(usuario, cliente_id)
    try:
        return actualizar_cliente(cliente_id=cliente_id, **cliente.model_dump(exclude_none=True))
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.delete("/{cliente_id}", response_model=ClienteRegistrado, summary="Eliminar un cliente")
def borrar_cliente(
    cliente_id: int,
    _: Annotated[dict, Depends(require_roles("admin"))],
):
    """Elimina un cliente sin pedidos, conforme a las reglas del backend."""
    try:
        return eliminar_cliente(cliente_id)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error
