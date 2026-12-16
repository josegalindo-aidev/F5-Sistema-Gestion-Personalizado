# ============================================================
# TESTS UNITARIOS - API WEBSOCKET Y SEGURIDAD
# ============================================================

import asyncio
import time
from unittest.mock import Mock

import pytest
from fastapi import FastAPI, HTTPException, WebSocketDisconnect
from fastapi.testclient import TestClient

from restaurante.api.routes import websocket as ws_module
from restaurante.core.exceptions import AuthenticationError
from restaurante.infrastructure.realtime.manager import ConnectionManager

pytestmark = pytest.mark.unit


ORIGIN_VALIDO = "http://127.0.0.1:8000"
TOKEN_VALIDO = "token-de-prueba"


# ============================================================
# 01. FIXTURES
# ============================================================


@pytest.fixture
def entorno(monkeypatch):
    """Preparar una API aislada sin acceso a MySQL."""

    manager = ConnectionManager()

    identidad = {
        "usuario_id": 19,
        "email": "cliente@test.com",
        "rol": "cliente",
        "cliente_id": 10,
        "empleado_id": None,
    }

    autenticacion = Mock(return_value=identidad)

    validacion = Mock(
        return_value={
            "sub": "19",
            "rol": "cliente",
            "iat": int(time.time()),
            "exp": int(time.time()) + 3600,
        }
    )

    monkeypatch.setattr(ws_module, "manager", manager)

    monkeypatch.setattr(
        ws_module,
        "get_current_user",
        autenticacion,
    )

    monkeypatch.setattr(
        ws_module,
        "validar_token_acceso",
        validacion,
    )

    app = FastAPI()
    app.include_router(ws_module.router)

    with TestClient(app) as client:
        yield client, manager, autenticacion, validacion


# ============================================================
# 02. CONEXIÓN AUTENTICADA
# ============================================================


def test_conexion_valida(entorno):

    client, manager, autenticacion, _ = entorno

    with client.websocket_connect(
        "/ws",
        headers={"origin": ORIGIN_VALIDO},
    ) as websocket:
        websocket.send_text(TOKEN_VALIDO)

        respuesta = websocket.receive_json()

        assert respuesta == {
            "tipo": "conexion_exitosa",
            "usuario_id": 19,
            "rol": "cliente",
        }

        assert len(manager.cliente_connections[10]) == 1

    autenticacion.assert_called_once_with(TOKEN_VALIDO)


# ============================================================
# 03. VALIDACIÓN DEL ORIGIN
# ============================================================


def test_origin_no_permitido(entorno):

    client, manager, autenticacion, _ = entorno

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            "/ws",
            headers={"origin": "https://sitio-externo.test"},
        ):
            pass

    autenticacion.assert_not_called()

    assert not manager.cliente_connections
    assert not manager.personal_connections


def test_origin_ausente(entorno):

    client, manager, autenticacion, _ = entorno

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws"):
            pass

    autenticacion.assert_not_called()

    assert not manager.cliente_connections
    assert not manager.personal_connections


# ============================================================
# 04. VALIDACIÓN DE LA AUTENTICACIÓN
# ============================================================


def test_token_invalido(entorno):

    client, manager, autenticacion, _ = entorno

    autenticacion.side_effect = HTTPException(
        status_code=401,
        detail="Token no válido.",
    )

    with client.websocket_connect(
        "/ws",
        headers={"origin": ORIGIN_VALIDO},
    ) as websocket:
        websocket.send_text("token-invalido")

        with pytest.raises(WebSocketDisconnect) as error:
            websocket.receive_json()

        assert error.value.code == 1008

    assert not manager.cliente_connections


def test_token_expirado(entorno):

    client, manager, _, validacion = entorno

    validacion.side_effect = AuthenticationError("El token de acceso ha expirado.")

    with client.websocket_connect(
        "/ws",
        headers={"origin": ORIGIN_VALIDO},
    ) as websocket:
        websocket.send_text("token-expirado")

        with pytest.raises(WebSocketDisconnect) as error:
            websocket.receive_json()

        assert error.value.code == 1008

    assert not manager.cliente_connections


# ============================================================
# 05. EXPIRACIÓN DURANTE LA CONEXIÓN
# ============================================================


def test_expiracion_durante_conexion(entorno):

    client, manager, _, validacion = entorno

    def validar_token_temporal(token):

        ahora = time.time()

        return {
            "sub": "19",
            "rol": "cliente",
            "iat": int(ahora) - 10,
            "exp": int(ahora) + 2,
        }

    validacion.side_effect = validar_token_temporal

    with client.websocket_connect(
        "/ws",
        headers={"origin": ORIGIN_VALIDO},
    ) as websocket:
        websocket.send_text(TOKEN_VALIDO)

        respuesta = websocket.receive_json()

        assert respuesta["tipo"] == "conexion_exitosa"

        # Esperar el cierre automático de la conexión.
        with pytest.raises(WebSocketDisconnect) as error:
            websocket.receive_json()

        assert error.value.code == 1008

    assert not manager.cliente_connections


# ============================================================
# 06. TIMEOUT DE AUTENTICACIÓN
# ============================================================


def test_timeout_autenticacion(entorno, monkeypatch):

    client, manager, autenticacion, _ = entorno

    wait_for_original = asyncio.wait_for

    async def wait_for_rapido(awaitable, timeout):

        return await wait_for_original(
            awaitable,
            timeout=0.1,
        )

    monkeypatch.setattr(
        ws_module.asyncio,
        "wait_for",
        wait_for_rapido,
    )

    with client.websocket_connect(
        "/ws",
        headers={"origin": ORIGIN_VALIDO},
    ) as websocket:
        # No enviar ningún token.
        with pytest.raises(WebSocketDisconnect) as error:
            websocket.receive_json()

        assert error.value.code == 1008

    autenticacion.assert_not_called()

    assert not manager.cliente_connections


# ============================================================
# 07. LIMPIEZA DE CONEXIONES
# ============================================================


def test_limpieza_tras_desconexion(entorno):

    client, manager, _, _ = entorno

    with client.websocket_connect(
        "/ws",
        headers={"origin": ORIGIN_VALIDO},
    ) as websocket:
        websocket.send_text(TOKEN_VALIDO)

        respuesta = websocket.receive_json()

        assert respuesta["tipo"] == "conexion_exitosa"
        assert 10 in manager.cliente_connections

    assert not manager.cliente_connections
    assert not manager.personal_connections
