"""Pruebas de autenticación, tokens y dependencias de seguridad."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import HTTPException

import restaurante.api.dependencies as dependencies
import restaurante.core.authentication as authentication
from restaurante.core.exceptions import AuthenticationError, NotFoundError, ValidationError

pytestmark = pytest.mark.unit
SECRET = "clave-de-pruebas-larga-de-mas-de-32-caracteres"


def test_hash_and_verify_password():
    hashed = authentication.hash_password("Una contraseña válida")
    assert hashed != "Una contraseña válida"
    assert authentication.verify_password("Una contraseña válida", hashed)
    assert not authentication.verify_password("otra contraseña", hashed)


@pytest.mark.parametrize("password", [None, "", "   "])
def test_hash_password_rechaza_valores_vacios(password):
    with pytest.raises(ValidationError):
        authentication.hash_password(password)


def test_token_round_trip(monkeypatch):
    monkeypatch.setattr(authentication.settings, "JWT_SECRET_KEY", SECRET)
    monkeypatch.setattr(authentication.settings, "JWT_ALGORITHM", "HS256")
    monkeypatch.setattr(authentication.settings, "JWT_ACCESS_TOKEN_EXPIRE_MINUTES", 10)
    token = authentication.generar_token_acceso({"usuario_id": 7, "rol": "admin"})
    claims = authentication.validar_token_acceso(token)
    assert claims["sub"] == "7"
    assert claims["rol"] == "admin"


@pytest.mark.parametrize("identity", [None, {}, {"usuario_id": 0, "rol": "admin"},
                                         {"usuario_id": 1, "rol": "desconocido"}])
def test_token_generation_rejects_invalid_identity(identity):
    with pytest.raises(ValidationError):
        authentication.generar_token_acceso(identity)


def test_token_validation_rejects_wrong_signature(monkeypatch):
    monkeypatch.setattr(authentication.settings, "JWT_SECRET_KEY", SECRET)
    monkeypatch.setattr(authentication.settings, "JWT_ALGORITHM", "HS256")
    token = jwt.encode(
        {"sub": "1", "rol": "cliente", "iat": datetime.now(UTC),
         "exp": datetime.now(UTC) + timedelta(minutes=5)},
        "una-clave-distinta-y-suficientemente-larga-para-jwt",
        algorithm="HS256",
    )
    with pytest.raises(AuthenticationError):
        authentication.validar_token_acceso(token)


def test_get_current_user_rechaza_token_sin_identidad(monkeypatch):
    monkeypatch.setattr(
        dependencies,
        "validar_token_acceso",
        lambda _: {"sub": "3", "rol": "admin"},
    )
    def usuario_no_encontrado(_):
        raise NotFoundError("Usuario no encontrado")

    monkeypatch.setattr(dependencies, "ver_usuario", usuario_no_encontrado)
    with pytest.raises(HTTPException) as error:
        dependencies.get_current_user("token")
    assert getattr(error.value, "status_code", None) == 401


def test_require_roles_rechaza_rol_no_autorizado():
    dependency = dependencies.require_roles("admin")
    with pytest.raises(HTTPException) as error:
        dependency({"rol": "cliente"})
    assert getattr(error.value, "status_code", None) == 403
