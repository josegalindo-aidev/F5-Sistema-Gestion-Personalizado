"""Pruebas de acceso a los menús según la identidad."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from restaurante.api.dependencies import get_current_user
from restaurante.api.routes import menus
from restaurante.core.config import settings
from restaurante.main import app

pytestmark = pytest.mark.unit


@pytest.fixture
def cliente_http():
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_visitante_solo_lista_menus_activos(cliente_http, monkeypatch):
    backend = Mock(return_value={"total": 0, "limit": 10, "offset": 0, "datos": []})
    monkeypatch.setattr(menus, "ver_menus", backend)
    assert cliente_http.get("/menus").status_code == 200
    backend.assert_called_once_with(menu_activo=1, limit=10, offset=0)
    assert cliente_http.get("/menus?menu_activo=0").status_code == 403


def test_cliente_solo_lista_menus_activos(cliente_http, monkeypatch):
    app.dependency_overrides[menus.usuario_opcional] = lambda: {"rol": "cliente", "cliente_id": 1}
    backend = Mock(return_value={"total": 0, "limit": 10, "offset": 0, "datos": []})
    monkeypatch.setattr(menus, "ver_menus", backend)
    assert cliente_http.get("/menus").status_code == 200
    backend.assert_called_once_with(menu_activo=1, limit=10, offset=0)
    assert cliente_http.get("/menus?menu_activo=0").status_code == 403


def test_personal_lista_activos_por_defecto_y_puede_filtrar_inactivos(cliente_http, monkeypatch):
    app.dependency_overrides[menus.usuario_opcional] = lambda: {"rol": "empleado", "empleado_id": 1}
    backend = Mock(return_value={"total": 0, "limit": 10, "offset": 0, "datos": []})
    monkeypatch.setattr(menus, "ver_menus", backend)

    assert cliente_http.get("/menus").status_code == 200
    backend.assert_called_with(menu_activo=1, limit=10, offset=0)
    assert cliente_http.get("/menus?menu_activo=0").status_code == 200
    backend.assert_called_with(menu_activo=0, limit=10, offset=0)


def test_cliente_no_consulta_menu_inactivo_por_id(cliente_http, monkeypatch):
    app.dependency_overrides[menus.usuario_opcional] = lambda: {"rol": "cliente", "cliente_id": 1}
    monkeypatch.setattr(menus, "ver_menu", Mock(return_value={"menu_id": 2, "menu_activo": 0}))
    assert cliente_http.get("/menus/2").status_code == 404


def test_personal_puede_consultar_menu_inactivo(cliente_http, monkeypatch):
    app.dependency_overrides[menus.usuario_opcional] = lambda: {"rol": "empleado", "empleado_id": 1}
    monkeypatch.setattr(menus, "ver_menu", Mock(return_value={"menu_id": 2, "menu_activo": 0}))
    assert cliente_http.get("/menus/2").status_code == 200


def test_visitante_no_consulta_menu_inactivo_por_id(cliente_http, monkeypatch):
    monkeypatch.setattr(menus, "ver_menu", Mock(return_value={"menu_id": 2, "menu_activo": 0}))
    assert cliente_http.get("/menus/2").status_code == 404


def test_token_invalido_no_se_trata_como_visitante(cliente_http, monkeypatch):
    monkeypatch.setattr(settings, "JWT_SECRET_KEY", "a" * 64)
    assert (
        cliente_http.get("/menus", headers={"Authorization": "Bearer invalido"}).status_code == 401
    )


def test_documentacion_indica_que_consulta_publica_es_opcionalmente_autenticada():
    esquema = app.openapi()["paths"]
    assert {} in esquema["/menus"]["get"]["security"]
    assert {} in esquema["/menus/{menu_id}"]["get"]["security"]


def test_admin_crea_menu_inactivo_por_defecto(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "admin", "empleado_id": 1}
    backend = Mock(return_value={"menu_id": 10})
    monkeypatch.setattr(menus, "crear_menu", backend)
    respuesta = cliente_http.post(
        "/menus",
        json={
            "nombre_menu": "Prueba",
            "entrante": 1,
            "principal": 2,
            "postre": 3,
            "bebida": 4,
            "menu_precio": "12.50",
        },
    )
    assert respuesta.status_code == 201
    assert backend.call_args.kwargs["menu_activo"] == 0


def test_cliente_no_puede_modificar_menu(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "cliente", "cliente_id": 1}
    backend = Mock()
    monkeypatch.setattr(menus, "actualizar_menu", backend)
    respuesta = cliente_http.patch("/menus/1", json={"menu_activo": 0})
    assert respuesta.status_code == 403
    backend.assert_not_called()


def test_conflicto_de_menu_se_traduce_a_409(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "admin", "empleado_id": 1}
    monkeypatch.setattr(
        menus, "actualizar_menu", Mock(side_effect=menus.ConflictError("conflicto"))
    )
    assert cliente_http.patch("/menus/1", json={"principal": 5}).status_code == 409


def test_admin_retira_menu_sin_eliminarlo(cliente_http, monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: {"rol": "admin", "empleado_id": 1}
    backend = Mock(return_value={"menu_id": 1, "menu_activo": 0})
    monkeypatch.setattr(menus, "actualizar_menu", backend)
    respuesta = cliente_http.delete("/menus/1")
    assert respuesta.status_code == 200
    assert respuesta.json()["menu_activo"] == 0
    backend.assert_called_once_with(menu_id=1, menu_activo=0)
