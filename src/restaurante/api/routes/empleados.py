"""Gestión de empleados y sus perfiles."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, SecretStr

from restaurante.api.dependencies import require_roles
from restaurante.api.safe_validation import RutaConValidacionSegura
from restaurante.core.exceptions import ConflictError, DatabaseError, NotFoundError, ValidationError
from restaurante.repositories import (
    actualizar_empleado,
    eliminar_empleado,
    registrar_empleado,
    ver_empleado,
    ver_empleados,
)

router = APIRouter(prefix="/empleados", tags=["Empleados"], route_class=RutaConValidacionSegura)
Admin = Annotated[dict, Depends(require_roles("admin"))]


class EmpleadoCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str
    apellido: str
    email: str
    password: SecretStr
    telefono: str | None = None
    rol: str = "empleado"


class EmpleadoActualizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str | None = None
    apellido: str | None = None
    email: str | None = None
    telefono: str | None = None


class EmpleadoRespuesta(BaseModel):
    empleado_id: int
    nombre: str
    apellido: str
    email: str
    telefono: str | None = None
    rol: str


class EmpleadosLista(BaseModel):
    total: int
    limit: int
    offset: int
    datos: list[EmpleadoRespuesta]


@router.get("", response_model=EmpleadosLista, summary="Listar empleados")
def listar_empleados(
    _: Admin,
    nombre: str | None = None,
    apellido: str | None = None,
    rol: str | None = None,
    limit: int = 10,
    offset: int = 0,
):
    try:
        return ver_empleados(nombre=nombre, apellido=apellido, rol=rol, limit=limit, offset=offset)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.get("/{empleado_id}", response_model=EmpleadoRespuesta, summary="Consultar un empleado")
def obtener_empleado(
    empleado_id: int,
    usuario: Annotated[dict, Depends(require_roles("empleado", "admin"))],
):
    if usuario["rol"] != "admin" and usuario["empleado_id"] != empleado_id:
        raise HTTPException(status_code=403, detail="No tienes acceso a este empleado.")
    try:
        return ver_empleado(empleado_id)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.post("", status_code=201, response_model=EmpleadoRespuesta, summary="Registrar empleado")
def crear_empleado(empleado: EmpleadoCrear, _: Admin):
    try:
        datos = empleado.model_dump(exclude={"password"})
        return registrar_empleado(**datos, password=empleado.password.get_secret_value())
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.patch("/{empleado_id}", response_model=EmpleadoRespuesta, summary="Actualizar empleado")
def modificar_empleado(empleado_id: int, empleado: EmpleadoActualizar, _: Admin):
    try:
        return actualizar_empleado(
            empleado_id=empleado_id, **empleado.model_dump(exclude_none=True)
        )
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error


@router.delete("/{empleado_id}", response_model=EmpleadoRespuesta, summary="Eliminar empleado")
def borrar_empleado(empleado_id: int, _: Admin):
    try:
        return eliminar_empleado(empleado_id)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error
