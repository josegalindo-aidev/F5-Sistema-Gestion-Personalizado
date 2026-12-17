# ============================================================
# EVENTS - EVENTOS DE NEGOCIO EN TIEMPO REAL
# ============================================================
#
# OBJETIVO:
# Centralizar las notificaciones relacionadas con los pedidos.
#
# RESPONSABILIDADES:
# 1. Definir los eventos de negocio.
# 2. Construir los mensajes.
# 3. Determinar los destinatarios.
# 4. Delegar el envío al ConnectionManager.
#
# Las notificaciones se generan después de completar
# correctamente las operaciones de negocio.
#
# No realiza consultas SQL ni modifica la base de datos.
#
# ============================================================

from restaurante.infrastructure.realtime.manager import manager

# ============================================================
# 01. PEDIDO PAGADO
# ============================================================


async def notificar_pedido_pagado(
    pedido_id: int,
) -> None:

    mensaje = {
        "tipo": "pedido_pagado",
        "pedido_id": pedido_id,
    }

    await manager.broadcast_personal(mensaje)


# ============================================================
# 02. PEDIDO CONFIRMADO
# ============================================================


async def notificar_pedido_confirmado(
    pedido_id: int,
    cliente_id: int,
) -> None:

    mensaje = {
        "tipo": "pedido_confirmado",
        "pedido_id": pedido_id,
        "estado": "confirmado",
    }

    await manager.send_cliente(cliente_id, mensaje)


# ============================================================
# 03. PEDIDO FINALIZADO
# ============================================================


async def notificar_pedido_finalizado(
    pedido_id: int,
    cliente_id: int,
) -> None:

    mensaje = {
        "tipo": "pedido_finalizado",
        "pedido_id": pedido_id,
        "estado": "finalizado",
    }

    await manager.send_cliente(cliente_id, mensaje)
