"""Consulta administrativa de pagos."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from restaurante.api.dependencies import require_roles
from restaurante.core.exceptions import DatabaseError, ValidationError
from restaurante.repositories import ver_pagos

router = APIRouter(prefix="/pagos", tags=["Pagos"])


@router.get("", summary="Listar pagos")
def listar_pagos(
    _: Annotated[dict, Depends(require_roles("admin"))],
    pedido_id: int | None = None,
    cliente_id: int | None = None,
    metodo_pago: str | None = None,
    fecha_desde: str | None = None,
    fecha_hasta: str | None = None,
    limit: int = 10,
    offset: int = 0,
):
    try:
        return ver_pagos(
            pedido_id=pedido_id,
            cliente_id=cliente_id,
            metodo_pago=metodo_pago,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            limit=limit,
            offset=offset,
        )
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error
