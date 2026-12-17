# ============================================================
# DEMO - PRUEBAS DE EVENTOS WEBSOCKET
# ============================================================
#
# Simula eventos de negocio sin modificar la base de datos.
# Los endpoints de prueba no forman parte de la API principal.
#
# ============================================================

from typing import Annotated

from fastapi import APIRouter, Depends

from restaurante.api.dependencies import require_roles
from restaurante.infrastructure.realtime.events import (
    notificar_pedido_confirmado,
    notificar_pedido_finalizado,
    notificar_pedido_pagado,
)
from restaurante.main import create_app

app = create_app()

router = APIRouter(prefix="/demo/ws", tags=["Demo WebSocket"])


# ============================================================
# 01. SIMULAR PAGO
# ============================================================


@router.post("/pago/{pedido_id}")
async def simular_pago(
    pedido_id: int,
    usuario: Annotated[dict, Depends(require_roles("cliente"))],
):
    await notificar_pedido_pagado(pedido_id)

    return {"mensaje": "Evento de pago enviado"}


# ============================================================
# 02. SIMULAR CONFIRMACIÓN
# ============================================================


@router.post("/confirmar/{pedido_id}/{cliente_id}")
async def simular_confirmacion(
    pedido_id: int,
    cliente_id: int,
    usuario: Annotated[
        dict,
        Depends(require_roles("empleado", "admin")),
    ],
):
    await notificar_pedido_confirmado(pedido_id, cliente_id)

    return {"mensaje": "Evento de confirmación enviado"}


# ============================================================
# 03. SIMULAR FINALIZACIÓN
# ============================================================


@router.post("/finalizar/{pedido_id}/{cliente_id}")
async def simular_finalizacion(
    pedido_id: int,
    cliente_id: int,
    usuario: Annotated[
        dict,
        Depends(require_roles("empleado", "admin")),
    ],
):
    await notificar_pedido_finalizado(pedido_id, cliente_id)

    return {"mensaje": "Evento de finalización enviado"}


app.include_router(router)
