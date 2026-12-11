import pytest
from fastapi.testclient import TestClient

from restaurante.main import app

pytestmark = pytest.mark.integration


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_web_platos_sirve_la_pagina_y_sus_recursos(client):
    response = client.get("/web/")

    assert response.status_code == 200
    assert "<h1>Restaurante Autoservicio</h1>" in response.text
    assert 'href="/web/styles.css"' in response.text
    assert 'src="/web/app.js"' in response.text

    for recurso in ("/web/styles.css", "/web/app.js"):
        respuesta_recurso = client.get(recurso)
        assert respuesta_recurso.status_code == 200
