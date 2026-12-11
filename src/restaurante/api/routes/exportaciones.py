"""Descarga administrativa de datos en formato CSV."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response

from restaurante.api.dependencies import require_roles
from restaurante.core.exceptions import DatabaseError, ValidationError
from restaurante.repositories.exportacion import (
    exportar_cierre_caja,
    exportar_pagos,
    exportar_pedidos,
)

router = APIRouter(prefix="/exportaciones", tags=["Exportación"])


@router.get("/{recurso}", summary="Exportar datos a CSV", response_class=Response)
def exportar_datos(
    recurso: Literal["pedidos", "pagos", "caja"],
    _: Annotated[dict, Depends(require_roles("admin"))],
):
    """Exporta todos los pedidos o pagos, o el cierre de caja de hoy."""
    try:
        exportadores = {
            "pedidos": exportar_pedidos,
            "pagos": exportar_pagos,
            "caja": exportar_cierre_caja,
        }
        contenido = exportadores[recurso]()
        return Response(
            content=contenido,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{recurso}.csv"'},
        )
    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Error interno de base de datos.") from error
