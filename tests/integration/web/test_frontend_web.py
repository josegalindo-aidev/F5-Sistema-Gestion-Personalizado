import re

import pytest
from fastapi.testclient import TestClient

from restaurante.main import app

pytestmark = pytest.mark.integration


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_web_sirve_inicio_y_sus_recursos(client):
    response = client.get("/web/")

    assert response.status_code == 200
    assert '<h1 id="home-title">Bienvenido al restaurante</h1>' in response.text
    assert 'href="/web/menus.html"' in response.text
    assert 'href="/web/home.css"' in response.text

    for recurso in ("/web/styles.css", "/web/home.css"):
        assert client.get(recurso).status_code == 200


def test_web_sirve_catalogo_de_menus_y_sus_recursos(client):
    response = client.get("/web/menus.html")

    assert response.status_code == 200
    assert "<h1>Menús activos</h1>" in response.text
    assert 'href="/web/menus.css"' in response.text
    assert 'src="/web/menus.js"' in response.text

    for recurso in ("/web/styles.css", "/web/home.css", "/web/menus.css", "/web/menus.js"):
        assert client.get(recurso).status_code == 200


def test_web_conserva_la_pagina_y_recursos_de_platos(client):
    response = client.get("/web/platos.html")

    assert response.status_code == 200
    assert "<h1>Consulta de platos</h1>" in response.text
    assert 'href="/web/styles.css"' in response.text
    assert 'src="/web/app.js"' in response.text
    assert 'src="/web/auth.js"' in response.text

    for recurso in (
        "/web/styles.css",
        "/web/app.js",
        "/web/auth.js",
    ):
        respuesta_recurso = client.get(recurso)
        assert respuesta_recurso.status_code == 200


@pytest.mark.parametrize("pagina", ["", "platos.html", "menus.html", "cierre-caja.html"])
def test_web_enlaza_gestion_de_pedidos_solo_para_el_personal(client, pagina):
    response = client.get(f"/web/{pagina}")

    assert response.status_code == 200
    assert re.search(
        r'href="/web/pedidos\.html"[^>]*data-roles="empleado admin" hidden', response.text
    )


def test_web_gestion_de_pedidos_usa_la_sesion_iniciada(client):
    response = client.get("/web/pedidos.html")

    assert response.status_code == 200
    assert "<h1>Gestión de pedidos</h1>" in response.text
    assert 'src="/web/auth.js"' in response.text
    assert 'type="password"' not in response.text

    for recurso in ("/web/pedidos.js", "/web/websocket.js", "/web/auth.js"):
        assert client.get(recurso).status_code == 200


def test_web_mantiene_el_panel_de_pruebas_sin_enlaces(client):
    assert client.get("/web/demo_websocket.html").status_code == 200
    assert client.get("/web/demo_websocket.js").status_code == 200

    for pagina in ("", "platos.html", "menus.html", "cierre-caja.html", "pedidos.html"):
        assert "demo_websocket" not in client.get(f"/web/{pagina}").text
