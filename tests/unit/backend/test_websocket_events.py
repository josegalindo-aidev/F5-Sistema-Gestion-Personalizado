
# ============================================================
# TESTS UNITARIOS - EVENTOS WEBSOCKET
# ============================================================

import asyncio
from unittest.mock import AsyncMock

import pytest

from restaurante.infrastructure.realtime import events


pytestmark = pytest.mark.unit


# ============================================================
# 01. PEDIDO PAGADO
# ============================================================

def test_notificar_pedido_pagado(monkeypatch):

    broadcast = AsyncMock()
    envio_cliente = AsyncMock()

    monkeypatch.setattr(
        events.manager,
        "broadcast_personal",
        broadcast,
    )

    monkeypatch.setattr(
        events.manager,
        "send_cliente",
        envio_cliente,
    )

    asyncio.run(
        events.notificar_pedido_pagado(27)
    )

    broadcast.assert_awaited_once_with({
        "tipo": "pedido_pagado",
        "pedido_id": 27,
    })

    envio_cliente.assert_not_awaited()


# ============================================================
# 02. PEDIDO CONFIRMADO
# ============================================================

def test_notificar_pedido_confirmado(monkeypatch):

    envio_cliente = AsyncMock()
    broadcast = AsyncMock()

    monkeypatch.setattr(
        events.manager,
        "send_cliente",
        envio_cliente,
    )

    monkeypatch.setattr(
        events.manager,
        "broadcast_personal",
        broadcast,
    )

    asyncio.run(
        events.notificar_pedido_confirmado(27, 10)
    )

    envio_cliente.assert_awaited_once_with(
        10,
        {
            "tipo": "pedido_confirmado",
            "pedido_id": 27,
            "estado": "confirmado",
        },
    )

    broadcast.assert_not_awaited()


# ============================================================
# 03. PEDIDO FINALIZADO
# ============================================================

def test_notificar_pedido_finalizado(monkeypatch):

    envio_cliente = AsyncMock()
    broadcast = AsyncMock()

    monkeypatch.setattr(
        events.manager,
        "send_cliente",
        envio_cliente,
    )

    monkeypatch.setattr(
        events.manager,
        "broadcast_personal",
        broadcast,
    )

    asyncio.run(
        events.notificar_pedido_finalizado(27, 10)
    )

    envio_cliente.assert_awaited_once_with(
        10,
        {
            "tipo": "pedido_finalizado",
            "pedido_id": 27,
            "estado": "finalizado",
        },
    )

    broadcast.assert_not_awaited()
