"""Comprueba los permisos de escritura del catálogo de platos."""

import pytest
from fastapi.testclient import TestClient

from restaurante.api.dependencies import get_current_user
from restaurante.main import app

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "metodo,ruta", [("post", "/platos"), ("patch", "/platos/1"), ("delete", "/platos/1")]
)
def test_sin_sesion_no_se_pueden_modificar_platos(metodo, ruta):
    with TestClient(app) as client:
        respuesta = client.request(metodo, ruta, json={})
    assert respuesta.status_code == 401


@pytest.mark.parametrize(
    "metodo,ruta", [("post", "/platos"), ("patch", "/platos/1"), ("delete", "/platos/1")]
)
def test_cliente_no_puede_modificar_platos(metodo, ruta):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 1}
    try:
        with TestClient(app) as client:
            respuesta = client.request(metodo, ruta, json={})
        assert respuesta.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_cliente_no_accede_al_catalogo_interno_de_platos():
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 1}
    try:
        with TestClient(app) as client:
            assert client.get("/platos").status_code == 403
            assert client.get("/platos/1").status_code == 403
    finally:
        app.dependency_overrides.clear()
