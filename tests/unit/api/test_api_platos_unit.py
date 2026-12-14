import pytest
from fastapi.testclient import TestClient

import restaurante.api.routes.platos as platos_route
from restaurante.api.dependencies import get_current_user
from restaurante.core.exceptions import DatabaseError, ValidationError
from restaurante.main import app

pytestmark = pytest.mark.unit


@pytest.fixture
def client():
    app.dependency_overrides[get_current_user] = lambda: {"rol": "empleado", "empleado_id": 1}
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_get_platos_devuelve_resultado_del_backend(monkeypatch, client):
    resultado = {
        "total": 1,
        "limit": 10,
        "offset": 0,
        "datos": [
            {
                "plato_id": 1,
                "nombre_plato": "Ensalada mixta",
                "tipo": "entrante",
                "precio": 3.5,
                "disponible": 1,
            }
        ],
    }

    def backend_simulado(**kwargs):
        assert kwargs == {
            "tipo": "principal",
            "disponible": None,
            "limit": 10,
            "offset": 0,
        }
        return resultado

    monkeypatch.setattr(platos_route, "ver_platos", backend_simulado)

    response = client.get("/platos", params={"tipo": "principal"})

    assert response.status_code == 200
    assert response.json() == resultado


def test_get_platos_devuelve_400_si_el_backend_rechaza_datos(monkeypatch, client):
    def backend_simulado(**kwargs):
        raise ValidationError("Tipo de plato no válido.")

    monkeypatch.setattr(platos_route, "ver_platos", backend_simulado)

    response = client.get("/platos", params={"tipo": "sopa"})

    assert response.status_code == 400
    assert response.json()["detail"] == "Tipo de plato no válido."


def test_get_platos_oculta_detalles_del_error_de_bbdd(monkeypatch, client):
    def backend_simulado(**kwargs):
        raise DatabaseError("Detalle técnico interno de MySQL.")

    monkeypatch.setattr(platos_route, "ver_platos", backend_simulado)

    response = client.get("/platos")

    assert response.status_code == 500
    assert response.json()["detail"] == "Error interno de base de datos."
    assert "Detalle técnico interno" not in response.text


def test_get_platos_devuelve_422_si_limit_no_es_entero(monkeypatch, client):
    def backend_no_deberia_ejecutarse(**kwargs):
        pytest.fail("FastAPI debería rechazar el parámetro antes de llamar al backend.")

    monkeypatch.setattr(platos_route, "ver_platos", backend_no_deberia_ejecutarse)

    response = client.get("/platos", params={"limit": "no-es-un-numero"})

    assert response.status_code == 422
