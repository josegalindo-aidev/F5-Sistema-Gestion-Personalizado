"""Pruebas HTTP de creación de pedidos sin escribir en la base de datos."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from restaurante.api.dependencies import get_current_user
from restaurante.api.routes import pedidos
from restaurante.main import app

pytestmark = pytest.mark.unit


@pytest.fixture
def cliente_http():
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_sin_autenticacion_devuelve_401(cliente_http):
    respuesta = cliente_http.post("/pedidos", json={"menus": [{"menu_id": 1, "cantidad": 1}]})
    assert respuesta.status_code == 401


def test_empleado_no_puede_crear_pedido(cliente_http):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "empleado", "empleado_id": 2}
    respuesta = cliente_http.post("/pedidos", json={"menus": [{"menu_id": 1, "cantidad": 1}]})
    assert respuesta.status_code == 403


def test_pedido_usa_identidad_autenticada(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    backend = Mock(return_value={"pedido_id": 3, "cliente_id": 7})
    monkeypatch.setattr(pedidos, "crear_pedido", backend)
    respuesta = cliente_http.post("/pedidos", json={"menus": [{"menu_id": 1, "cantidad": 2}]})
    assert respuesta.status_code == 201
    backend.assert_called_once_with(cliente_id=7, menus=[{"menu_id": 1, "cantidad": 2}])


@pytest.mark.parametrize("campo", ["cliente_id", "importe"])
def test_rechaza_identidad_o_importe_enviados_por_cliente(cliente_http, monkeypatch, campo):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    backend = Mock()
    monkeypatch.setattr(pedidos, "crear_pedido", backend)
    respuesta = cliente_http.post(
        "/pedidos", json={"menus": [{"menu_id": 1, "cantidad": 1}], campo: 999}
    )
    assert respuesta.status_code == 422
    backend.assert_not_called()


@pytest.mark.parametrize(
    ("excepcion", "codigo"),
    [
        (pedidos.ValidationError, 400),
        (pedidos.NotFoundError, 404),
        (pedidos.ConflictError, 409),
        (pedidos.DatabaseError, 500),
    ],
)
def test_traduce_errores_del_backend(cliente_http, monkeypatch, excepcion, codigo):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    monkeypatch.setattr(pedidos, "crear_pedido", Mock(side_effect=excepcion("error de prueba")))
    respuesta = cliente_http.post("/pedidos", json={"menus": [{"menu_id": 1, "cantidad": 1}]})
    assert respuesta.status_code == codigo
    if codigo == 500:
        assert respuesta.json()["detail"] == "Error interno de base de datos."


def test_pago_propio_llama_al_backend(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    monkeypatch.setattr(pedidos, "ver_pedido", Mock(return_value={"cliente_id": 7}))
    backend = Mock(return_value={"pedido_id": 3, "importe": 12.5})
    monkeypatch.setattr(pedidos, "registrar_pago", backend)
    respuesta = cliente_http.post("/pedidos/3/pago", json={"metodo_pago": "tarjeta"})
    assert respuesta.status_code == 201
    backend.assert_called_once_with(pedido_id=3, metodo_pago="tarjeta")


def test_cliente_no_puede_pagar_pedido_ajeno(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    monkeypatch.setattr(pedidos, "ver_pedido", Mock(return_value={"cliente_id": 8}))
    backend = Mock()
    monkeypatch.setattr(pedidos, "registrar_pago", backend)
    respuesta = cliente_http.post("/pedidos/3/pago", json={"metodo_pago": "tarjeta"})
    assert respuesta.status_code == 403
    backend.assert_not_called()


def test_pago_no_acepta_importe_enviado_por_cliente(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    backend = Mock()
    monkeypatch.setattr(pedidos, "registrar_pago", backend)
    respuesta = cliente_http.post(
        "/pedidos/3/pago", json={"metodo_pago": "tarjeta", "importe": 0.01}
    )
    assert respuesta.status_code == 422
    backend.assert_not_called()


def test_pago_sin_autenticacion_devuelve_401(cliente_http):
    respuesta = cliente_http.post("/pedidos/3/pago", json={"metodo_pago": "tarjeta"})
    assert respuesta.status_code == 401


def test_cliente_solo_lista_sus_pedidos(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    backend = Mock(return_value={"total": 0, "limit": 10, "offset": 0, "datos": []})
    monkeypatch.setattr(pedidos, "ver_pedidos", backend)
    respuesta = cliente_http.get("/pedidos")
    assert respuesta.status_code == 200
    backend.assert_called_once_with(
        cliente_id=7,
        empleado_id=None,
        estado=None,
        fecha=None,
        sin_asignar=False,
        limit=10,
        offset=0,
    )


def test_cliente_no_puede_ver_pedido_ajeno(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    monkeypatch.setattr(pedidos, "ver_pedido", Mock(return_value={"cliente_id": 8}))
    respuesta = cliente_http.get("/pedidos/3")
    assert respuesta.status_code == 403


def test_cliente_no_puede_ver_pago_ajeno(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    monkeypatch.setattr(pedidos, "ver_pedido", Mock(return_value={"cliente_id": 8}))
    backend = Mock()
    monkeypatch.setattr(pedidos, "ver_pagos", backend)
    assert cliente_http.get("/pedidos/3/pago").status_code == 403
    backend.assert_not_called()


def test_pago_inexistente_devuelve_404(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    monkeypatch.setattr(pedidos, "ver_pedido", Mock(return_value={"cliente_id": 7}))
    monkeypatch.setattr(pedidos, "ver_pagos", Mock(return_value={"datos": []}))
    assert cliente_http.get("/pedidos/3/pago").status_code == 404


def test_cliente_no_puede_cancelar_pedido_ajeno(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 7}
    monkeypatch.setattr(pedidos, "ver_pedido", Mock(return_value={"cliente_id": 8}))
    backend = Mock()
    monkeypatch.setattr(pedidos, "eliminar_pedido", backend)
    assert cliente_http.delete("/pedidos/3").status_code == 403
    backend.assert_not_called()


def test_empleado_reclama_pedido_con_su_identidad(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "empleado", "empleado_id": 2}
    backend = Mock(return_value={"pedido_id": 3})
    monkeypatch.setattr(pedidos, "reclamar_pedido", backend)
    assert cliente_http.patch("/pedidos/3/asignacion").status_code == 200
    backend.assert_called_once_with(pedido_id=3, empleado_id=2)


def test_finalizar_no_admite_estados_arbitrarios(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "empleado", "empleado_id": 2}
    backend = Mock()
    monkeypatch.setattr(pedidos, "finalizar_pedido", backend)
    assert cliente_http.patch("/pedidos/3/estado", json={"estado": "pendiente"}).status_code == 422
    backend.assert_not_called()
