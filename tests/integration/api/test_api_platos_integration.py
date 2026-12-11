import pytest
from fastapi.testclient import TestClient

from restaurante.main import app

pytestmark = pytest.mark.integration


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_get_platos_lee_la_primera_pagina_de_mysql(client):
    response = client.get("/platos")

    assert response.status_code == 200
    payload = response.json()

    assert payload["total"] == 16
    assert payload["limit"] == 10
    assert payload["offset"] == 0
    assert len(payload["datos"]) == 10


def test_get_platos_filtra_por_tipo_desde_mysql(client):
    response = client.get("/platos", params={"tipo": "principal"})

    assert response.status_code == 200
    payload = response.json()

    assert payload["total"] == 4
    assert len(payload["datos"]) == 4
    assert all(plato["tipo"] == "principal" for plato in payload["datos"])
