"""Consulta administrativa del cierre de caja."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from restaurante.api.dependencies import require_roles
from restaurante.core.exceptions import DatabaseError, ValidationError
from restaurante.repositories import cierre_caja

router = APIRouter(prefix="/caja", tags=["Caja"])


@router.get("/cierre", summary="Consultar el cierre de caja")
def consultar_cierre(_: Annotated[dict, Depends(require_roles("admin"))], fecha: str | None = None):
    """Devuelve el resumen de ingresos de la fecha indicada (YYYY-MM-DD)."""
    try:
        return cierre_caja(fecha=fecha)
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error
