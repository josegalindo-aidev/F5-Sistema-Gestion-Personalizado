"""Endpoints para el registro de clientes."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, SecretStr

from restaurante.core.exceptions import ConflictError, DatabaseError, ValidationError
from restaurante.repositories import registrar_cliente

router = APIRouter(prefix="/clientes", tags=["Clientes"])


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
