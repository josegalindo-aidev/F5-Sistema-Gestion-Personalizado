"""Contrato HTTP de inicio de sesión y consulta de identidad."""

import pytest
from fastapi.testclient import TestClient

import restaurante.api.routes.authentication as auth_route
from restaurante.api.dependencies import get_current_user
from restaurante.core.exceptions import AuthenticationError, ValidationError
from restaurante.main import app

pytestmark = pytest.mark.unit


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_login_autentica_y_devuelve_token(monkeypatch, client):
    monkeypatch.setattr(
        auth_route,
        "autenticar_usuario",
        lambda email, password: {"usuario_id": 4, "rol": "cliente"},
    )
    monkeypatch.setattr(auth_route, "generar_token_acceso", lambda identity: "jwt-test")

    response = client.post(
        "/auth/login", data={"username": "cliente@example.com", "password": "password"}
    )

    assert response.status_code == 200
    assert response.json() == {"access_token": "jwt-test", "token_type": "bearer"}


@pytest.mark.parametrize(
    ("exception", "status", "detail"),
    [
        (ValidationError("Datos inválidos"), 400, "Datos inválidos"),
        (AuthenticationError("Credenciales secretas"), 401, "Email o contraseña incorrectos."),
    ],
)
def test_login_traduce_errores_de_autenticacion(monkeypatch, client, exception, status, detail):
    def reject_login(**kwargs):
        raise exception

    monkeypatch.setattr(auth_route, "autenticar_usuario", reject_login)
    response = client.post(
        "/auth/login", data={"username": "cliente@example.com", "password": "password"}
    )

    assert response.status_code == status
    assert response.json()["detail"] == detail


def test_me_devuelve_identidad_sin_consultar_credenciales(client):
    identity = {
        "usuario_id": 4,
        "email": "cliente@example.com",
        "rol": "cliente",
        "cliente_id": 2,
        "empleado_id": None,
    }
    app.dependency_overrides[get_current_user] = lambda: identity
    try:
        response = client.get("/auth/me")
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 200
    assert response.json() == identity
