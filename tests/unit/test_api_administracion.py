"""Permisos de las consultas y operaciones administrativas."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from restaurante.api.dependencies import get_current_user
from restaurante.api.routes import empleados, exportaciones, usuarios
from restaurante.main import app

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "ruta",
    ["/usuarios", "/roles", "/caja/cierre", "/pagos", "/empleados", "/exportaciones/pedidos"],
)
def test_sin_sesion_no_hay_acceso_administrativo(ruta):
    with TestClient(app) as client:
        assert client.get(ruta).status_code == 401


@pytest.mark.parametrize(
    "ruta",
    ["/usuarios", "/roles", "/caja/cierre", "/pagos", "/empleados", "/exportaciones/pedidos"],
)
def test_cliente_no_tiene_acceso_administrativo(ruta):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 1}
    try:
        with TestClient(app) as client:
            assert client.get(ruta).status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_empleado_no_puede_ver_perfil_de_otro(monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "empleado", "empleado_id": 1}
    backend = Mock()
    monkeypatch.setattr(empleados, "ver_empleado", backend)
    try:
        with TestClient(app) as client:
            assert client.get("/empleados/2").status_code == 403
        backend.assert_not_called()
    finally:
        app.dependency_overrides.clear()


def test_admin_descarga_exportacion_csv(monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "admin", "empleado_id": 1}
    monkeypatch.setattr(exportaciones, "exportar_pedidos", Mock(return_value="pedido_id\n1\n"))
    try:
        with TestClient(app) as client:
            respuesta = client.get("/exportaciones/pedidos")
        assert respuesta.status_code == 200
        assert respuesta.headers["content-type"].startswith("text/csv")
        assert respuesta.text == "pedido_id\n1\n"
    finally:
        app.dependency_overrides.clear()


def test_error_de_registro_de_empleado_no_devuelve_contrasena():
    app.dependency_overrides[get_current_user] = lambda: {"rol": "admin", "empleado_id": 1}
    try:
        with TestClient(app) as client:
            respuesta = client.post(
                "/empleados",
                json={"apellido": "Ejemplo", "email": "a@b.es", "password": "valor-privado"},
            )
        assert respuesta.status_code == 422
        assert "valor-privado" not in respuesta.text
    finally:
        app.dependency_overrides.clear()


def test_listado_de_usuarios_no_expone_hash(monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "admin", "empleado_id": 1}
    datos = {
        "total": 1,
        "limit": 10,
        "offset": 0,
        "datos": [
            {"usuario_id": 1, "email": "a@b.es", "rol": "cliente", "password_hash": "secreto"}
        ],
    }
    monkeypatch.setattr(usuarios, "ver_usuarios", Mock(return_value=datos))
    try:
        with TestClient(app) as client:
            respuesta = client.get("/usuarios")
        assert respuesta.status_code == 200
        assert "password_hash" not in respuesta.text
        assert "secreto" not in respuesta.text
    finally:
        app.dependency_overrides.clear()
