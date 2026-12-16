
# ============================================================
# TESTS UNITARIOS - WEBSOCKET CONNECTION MANAGER
# ============================================================

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from restaurante.infrastructure.realtime.manager import ConnectionManager


pytestmark = pytest.mark.unit


# ============================================================
# 01. FIXTURES Y FUNCIONES AUXILIARES
# ============================================================

@pytest.fixture
def manager():
    """Crear un gestor independiente para cada prueba."""
    return ConnectionManager()


def crear_websocket():
    """Simular una conexión WebSocket sin servidor real."""
    websocket = MagicMock()
    websocket.send_json = AsyncMock()
    return websocket


def crear_identidad(rol, cliente_id=None):
    """Crear una identidad simulada."""
    return {
        "usuario_id": 1,
        "rol": rol,
        "cliente_id": cliente_id,
        "empleado_id": 1 if rol in ("empleado", "admin") else None,
    }


# ============================================================
# 02. TESTS DE CONEXIÓN
# ============================================================

@pytest.mark.parametrize("rol", ["empleado", "admin"])
def test_conectar_personal(manager, rol):

    websocket = crear_websocket()

    asyncio.run(
        manager.connect(websocket, crear_identidad(rol))
    )

    assert websocket in manager.personal_connections


def test_conectar_cliente(manager):

    websocket = crear_websocket()

    asyncio.run(
        manager.connect(
            websocket,
            crear_identidad("cliente", cliente_id=10),
        )
    )

    assert websocket in manager.cliente_connections[10]
    assert websocket not in manager.personal_connections


def test_varias_conexiones_mismo_cliente(manager):

    ws1 = crear_websocket()
    ws2 = crear_websocket()

    async def escenario():
        identidad = crear_identidad("cliente", cliente_id=10)

        await manager.connect(ws1, identidad)
        await manager.connect(ws2, identidad)

    asyncio.run(escenario())

    assert manager.cliente_connections[10] == {ws1, ws2}


# ============================================================
# 03. TESTS DE DESCONEXIÓN
# ============================================================

def test_desconectar_personal(manager):

    websocket = crear_websocket()

    asyncio.run(
        manager.connect(
            websocket,
            crear_identidad("empleado"),
        )
    )

    manager.disconnect(websocket)

    assert websocket not in manager.personal_connections


def test_desconectar_cliente(manager):

    websocket = crear_websocket()

    asyncio.run(
        manager.connect(
            websocket,
            crear_identidad("cliente", cliente_id=10),
        )
    )

    manager.disconnect(websocket)

    assert 10 not in manager.cliente_connections


def test_desconectar_solo_una_conexion(manager):

    ws1 = crear_websocket()
    ws2 = crear_websocket()

    async def escenario():
        identidad = crear_identidad("cliente", cliente_id=10)

        await manager.connect(ws1, identidad)
        await manager.connect(ws2, identidad)

    asyncio.run(escenario())

    manager.disconnect(ws1)

    assert manager.cliente_connections[10] == {ws2}


def test_desconectar_websocket_no_registrado(manager):

    websocket = crear_websocket()

    manager.disconnect(websocket)

    assert not manager.personal_connections
    assert not manager.cliente_connections


# ============================================================
# 04. TESTS DE BROADCAST AL PERSONAL
# ============================================================

def test_broadcast_solo_personal(manager):

    empleado = crear_websocket()
    admin = crear_websocket()
    cliente = crear_websocket()

    mensaje = {
        "tipo": "pedido_pagado",
        "pedido_id": 27,
    }

    async def escenario():

        await manager.connect(
            empleado,
            crear_identidad("empleado"),
        )

        await manager.connect(
            admin,
            crear_identidad("admin"),
        )

        await manager.connect(
            cliente,
            crear_identidad("cliente", cliente_id=10),
        )

        await manager.broadcast_personal(mensaje)

    asyncio.run(escenario())

    empleado.send_json.assert_awaited_once_with(mensaje)
    admin.send_json.assert_awaited_once_with(mensaje)
    cliente.send_json.assert_not_awaited()


def test_broadcast_elimina_conexion_fallida(manager):

    websocket = crear_websocket()
    websocket.send_json.side_effect = RuntimeError(
        "Conexion cerrada"
    )

    async def escenario():

        await manager.connect(
            websocket,
            crear_identidad("empleado"),
        )

        await manager.broadcast_personal(
            {"tipo": "pedido_pagado"}
        )

    asyncio.run(escenario())

    assert websocket not in manager.personal_connections


# ============================================================
# 05. TESTS DE MENSAJES PRIVADOS
# ============================================================

def test_send_cliente_aislamiento(manager):

    cliente_a = crear_websocket()
    cliente_b = crear_websocket()
    empleado = crear_websocket()

    mensaje = {
        "tipo": "pedido_confirmado",
        "pedido_id": 27,
        "estado": "confirmado",
    }

    async def escenario():

        await manager.connect(
            cliente_a,
            crear_identidad("cliente", cliente_id=10),
        )

        await manager.connect(
            cliente_b,
            crear_identidad("cliente", cliente_id=11),
        )

        await manager.connect(
            empleado,
            crear_identidad("empleado"),
        )

        await manager.send_cliente(10, mensaje)

    asyncio.run(escenario())

    cliente_a.send_json.assert_awaited_once_with(mensaje)
    cliente_b.send_json.assert_not_awaited()
    empleado.send_json.assert_not_awaited()


def test_send_cliente_desconectado(manager):

    asyncio.run(
        manager.send_cliente(
            999,
            {"tipo": "pedido_confirmado"},
        )
    )

    assert not manager.cliente_connections


def test_send_cliente_varias_conexiones(manager):

    ws1 = crear_websocket()
    ws2 = crear_websocket()

    mensaje = {
        "tipo": "pedido_finalizado",
        "pedido_id": 27,
        "estado": "finalizado",
    }

    async def escenario():

        identidad = crear_identidad(
            "cliente",
            cliente_id=10,
        )

        await manager.connect(ws1, identidad)
        await manager.connect(ws2, identidad)

        await manager.send_cliente(10, mensaje)

    asyncio.run(escenario())

    ws1.send_json.assert_awaited_once_with(mensaje)
    ws2.send_json.assert_awaited_once_with(mensaje)


def test_send_cliente_elimina_conexion_fallida(manager):

    websocket = crear_websocket()

    websocket.send_json.side_effect = RuntimeError(
        "Conexion cerrada"
    )

    async def escenario():

        await manager.connect(
            websocket,
            crear_identidad("cliente", cliente_id=10),
        )

        await manager.send_cliente(
            10,
            {"tipo": "pedido_finalizado"},
        )

    asyncio.run(escenario())

    assert 10 not in manager.cliente_connections
