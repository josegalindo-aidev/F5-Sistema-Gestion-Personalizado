"""Las rutas de pedidos avisan solo cuando la operación se completa."""

import logging
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient

from restaurante.api.dependencies import get_current_user
from restaurante.api.routes import pedidos
from restaurante.main import app

pytestmark = pytest.mark.unit

CLIENTE = {"rol": "cliente", "cliente_id": 7}
EMPLEADO = {"rol": "empleado", "empleado_id": 2}
PEDIDO = {"pedido_id": 3, "cliente_id": 7}

# Operación, usuario, petición, función del repositorio, aviso y sus argumentos.
OPERACIONES = [
    pytest.param(
        CLIENTE,
        ("POST", "/pedidos/3/pago", {"metodo_pago": "tarjeta"}),
        "registrar_pago",
        "notificar_pedido_pagado",
        (3,),
        id="pago",
    ),
    pytest.param(
        EMPLEADO,
        ("PATCH", "/pedidos/3/asignacion", None),
        "reclamar_pedido",
        "notificar_pedido_confirmado",
        (3, 7),
        id="reclamacion",
    ),
    pytest.param(
        EMPLEADO,
        ("PATCH", "/pedidos/3/estado", {"estado": "finalizado"}),
        "finalizar_pedido",
        "notificar_pedido_finalizado",
        (3, 7),
        id="finalizacion",
    ),
]

AVISOS = (
    "notificar_pedido_pagado",
    "notificar_pedido_confirmado",
    "notificar_pedido_finalizado",
)


@pytest.fixture
def cliente_http():
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def avisos(monkeypatch):
    falsos = {nombre: AsyncMock() for nombre in AVISOS}

    for nombre, falso in falsos.items():
        monkeypatch.setattr(pedidos, nombre, falso)

    return falsos


def preparar(monkeypatch, usuario, funcion, **opciones):
    app.dependency_overrides[get_current_user] = lambda: usuario
    monkeypatch.setattr(pedidos, "ver_pedido", Mock(return_value=PEDIDO))
    monkeypatch.setattr(pedidos, funcion, Mock(**opciones))


def pedir(client, peticion):
    metodo, ruta, cuerpo = peticion

    return client.request(metodo, ruta, json=cuerpo)


@pytest.mark.parametrize(("usuario", "peticion", "funcion", "aviso", "argumentos"), OPERACIONES)
def test_sends_only_the_matching_notification(
    cliente_http, monkeypatch, avisos, usuario, peticion, funcion, aviso, argumentos
):
    preparar(monkeypatch, usuario, funcion, return_value=PEDIDO)

    assert pedir(cliente_http, peticion).is_success

    avisos[aviso].assert_awaited_once_with(*argumentos)

    for nombre in AVISOS:
        if nombre != aviso:
            avisos[nombre].assert_not_awaited()


@pytest.mark.parametrize(("usuario", "peticion", "funcion", "aviso", "argumentos"), OPERACIONES)
@pytest.mark.parametrize(
    "error",
    [pedidos.ValidationError, pedidos.NotFoundError, pedidos.ConflictError, pedidos.DatabaseError],
)
def test_failed_operation_sends_nothing(
    cliente_http, monkeypatch, avisos, usuario, peticion, funcion, aviso, argumentos, error
):
    preparar(monkeypatch, usuario, funcion, side_effect=error("fallo de prueba"))

    assert pedir(cliente_http, peticion).is_error

    avisos[aviso].assert_not_awaited()


@pytest.mark.parametrize(("usuario", "peticion", "funcion", "aviso", "argumentos"), OPERACIONES)
def test_notification_failure_is_logged_and_keeps_the_result(
    cliente_http, monkeypatch, avisos, caplog, usuario, peticion, funcion, aviso, argumentos
):
    preparar(monkeypatch, usuario, funcion, return_value=PEDIDO)
    avisos[aviso].side_effect = RuntimeError("sin conexión")

    with caplog.at_level(logging.ERROR, logger=pedidos.__name__):
        respuesta = pedir(cliente_http, peticion)

    assert respuesta.is_success
    assert respuesta.json() == PEDIDO
    assert "Error al notificar" in caplog.text
