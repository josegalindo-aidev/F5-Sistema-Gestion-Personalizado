import pytest
from fastapi.testclient import TestClient

import restaurante.api.routes.menus as menus_route
from restaurante.main import app

pytestmark = pytest.mark.unit


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.mark.parametrize("params", [{}, {"menu_activo": 1}], ids=["sin-filtro", "activos"])
def test_get_menus_solicita_solo_activos(monkeypatch, client, params):
    resultado = {
        "total": 1,
        "limit": 10,
        "offset": 0,
        "datos": [{"menu_id": 1, "menu_activo": 1}],
    }

    def backend_simulado(**kwargs):
        assert kwargs == {"menu_activo": 1, "limit": 10, "offset": 0}
        return resultado

    monkeypatch.setattr(menus_route, "ver_menus", backend_simulado)

    response = client.get("/menus", params=params)

    assert response.status_code == 200
    assert response.json() == resultado


def test_get_menus_rechaza_filtro_de_inactivos_sin_llamar_al_backend(monkeypatch, client):
    def backend_no_deberia_ejecutarse(**kwargs):
        pytest.fail("La API no debe solicitar menús inactivos al backend.")

    monkeypatch.setattr(menus_route, "ver_menus", backend_no_deberia_ejecutarse)

    response = client.get("/menus", params={"menu_activo": 0})

    assert response.status_code == 422


def test_get_menus_transmite_paginacion(monkeypatch, client):
    def backend_simulado(**kwargs):
        assert kwargs == {"menu_activo": 1, "limit": 5, "offset": 10}
        return {"total": 0, "limit": 5, "offset": 10, "datos": []}

    monkeypatch.setattr(menus_route, "ver_menus", backend_simulado)

    response = client.get("/menus", params={"limit": 5, "offset": 10})

    assert response.status_code == 200
    assert response.json() == {"total": 0, "limit": 5, "offset": 10, "datos": []}


@pytest.mark.parametrize(
    ("menu_activo", "status_code"),
    [(1, 200), (0, 404)],
    ids=["menu-activo", "menu-inactivo-oculto"],
)
def test_get_menu_por_id_solo_muestra_activos(monkeypatch, client, menu_activo, status_code):
    menu = {"menu_id": 7, "menu_activo": menu_activo}
    monkeypatch.setattr(menus_route, "ver_menu", lambda menu_id: menu)

    response = client.get("/menus/7")

    assert response.status_code == status_code
    if status_code == 200:
        assert response.json() == menu
    else:
        assert response.json()["detail"] == "Menú no encontrado."
