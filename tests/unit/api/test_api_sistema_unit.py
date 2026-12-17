"""Endpoint de comprobación del servidor."""

import pytest
from fastapi.testclient import TestClient

from restaurante.main import app

pytestmark = pytest.mark.unit


def test_la_raiz_confirma_que_el_servidor_funciona():
    respuesta = TestClient(app).get("/")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "mensaje": "API del restaurante en funcionamiento",
        "estado": "OK",
    }
