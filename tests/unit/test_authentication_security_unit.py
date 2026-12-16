"""Pruebas de autenticación, tokens y dependencias de seguridad."""

from datetime import UTC, datetime, timedelta

import jwt
import mysql.connector
import pytest
from fastapi import HTTPException

import restaurante.api.dependencies as dependencies
import restaurante.core.authentication as authentication
from restaurante.core.exceptions import (
    AuthenticationError,
    DatabaseError,
    NotFoundError,
    RestauranteError,
    ValidationError,
)

pytestmark = pytest.mark.unit
SECRET = "clave-de-pruebas-larga-de-mas-de-32-caracteres"


class AuthCursor:
    def __init__(self, user=None, fail=False):
        self.user = user
        self.fail = fail
        self.executed = []
        self.closed = False

    def execute(self, sql, params):
        self.executed.append((sql, params))
        if self.fail:
            raise mysql.connector.Error("simulated database failure")

    def fetchone(self):
        return self.user

    def close(self):
        self.closed = True


class AuthConnection:
    def __init__(self, cursor):
        self.cursor_fake = cursor
        self.closed = False

    def cursor(self, **kwargs):
        assert kwargs == {"dictionary": True}
        return self.cursor_fake

    def close(self):
        self.closed = True


def test_hash_and_verify_password():
    hashed = authentication.hash_password("Una contraseña válida")
    assert hashed != "Una contraseña válida"
    assert authentication.verify_password("Una contraseña válida", hashed)
    assert not authentication.verify_password("otra contraseña", hashed)


@pytest.mark.parametrize("password", [None, "", "   "])
def test_hash_password_rechaza_valores_vacios(password):
    with pytest.raises(ValidationError):
        authentication.hash_password(password)


def test_authenticate_user_returns_public_identity_and_closes_connection(monkeypatch):
    user = {
        "usuario_id": 4,
        "email": "ana@example.com",
        "password_hash": "stored-hash",
        "rol": "cliente",
        "cliente_id": 2,
        "empleado_id": None,
    }
    cursor = AuthCursor(user)
    connection = AuthConnection(cursor)
    monkeypatch.setattr(authentication, "get_connection", lambda: connection)
    monkeypatch.setattr(authentication, "verify_password", lambda password, hashed: True)

    identity = authentication.autenticar_usuario(" ANA@EXAMPLE.COM ", "secure-password")

    assert identity == {
        "usuario_id": 4,
        "email": "ana@example.com",
        "rol": "cliente",
        "cliente_id": 2,
        "empleado_id": None,
    }
    assert "password_hash" not in identity
    assert cursor.executed[0][1] == ("ana@example.com",)
    assert cursor.closed and connection.closed


def test_authenticate_missing_user_uses_dummy_hash_and_returns_generic_error(monkeypatch):
    cursor = AuthCursor()
    connection = AuthConnection(cursor)
    verify_calls = []
    monkeypatch.setattr(authentication, "get_connection", lambda: connection)
    monkeypatch.setattr(
        authentication,
        "verify_password",
        lambda password, hashed: verify_calls.append((password, hashed)),
    )

    with pytest.raises(AuthenticationError, match="Email o contraseña incorrectos"):
        authentication.autenticar_usuario("nadie@example.com", "secure-password")

    assert verify_calls == [("secure-password", authentication._dummy_password_hash)]
    assert cursor.closed and connection.closed


def test_authenticate_wrong_password_is_rejected(monkeypatch):
    user = {
        "usuario_id": 4,
        "email": "ana@example.com",
        "password_hash": "stored-hash",
        "rol": "cliente",
        "cliente_id": 2,
        "empleado_id": None,
    }
    cursor = AuthCursor(user)
    connection = AuthConnection(cursor)
    monkeypatch.setattr(authentication, "get_connection", lambda: connection)
    monkeypatch.setattr(authentication, "verify_password", lambda password, hashed: False)

    with pytest.raises(AuthenticationError, match="Email o contraseña incorrectos"):
        authentication.autenticar_usuario("ana@example.com", "wrong-password")

    assert cursor.closed and connection.closed


def test_authenticate_inconsistent_profile_is_internal_error(monkeypatch):
    user = {
        "usuario_id": 4,
        "email": "ana@example.com",
        "password_hash": "stored-hash",
        "rol": "cliente",
        "cliente_id": None,
        "empleado_id": None,
    }
    cursor = AuthCursor(user)
    connection = AuthConnection(cursor)
    monkeypatch.setattr(authentication, "get_connection", lambda: connection)
    monkeypatch.setattr(authentication, "verify_password", lambda password, hashed: True)

    with pytest.raises(RestauranteError):
        authentication.autenticar_usuario("ana@example.com", "secure-password")

    assert cursor.closed and connection.closed


def test_authenticate_database_error_is_translated_and_closes_resources(monkeypatch):
    cursor = AuthCursor(fail=True)
    connection = AuthConnection(cursor)
    monkeypatch.setattr(authentication, "get_connection", lambda: connection)

    with pytest.raises(DatabaseError):
        authentication.autenticar_usuario("ana@example.com", "secure-password")

    assert cursor.closed and connection.closed


def test_token_round_trip(monkeypatch):
    monkeypatch.setattr(authentication.settings, "JWT_SECRET_KEY", SECRET)
    monkeypatch.setattr(authentication.settings, "JWT_ALGORITHM", "HS256")
    monkeypatch.setattr(authentication.settings, "JWT_ACCESS_TOKEN_EXPIRE_MINUTES", 10)
    token = authentication.generar_token_acceso({"usuario_id": 7, "rol": "admin"})
    claims = authentication.validar_token_acceso(token)
    assert claims["sub"] == "7"
    assert claims["rol"] == "admin"


@pytest.mark.parametrize(
    "identity",
    [None, {}, {"usuario_id": 0, "rol": "admin"}, {"usuario_id": 1, "rol": "desconocido"}],
)
def test_token_generation_rejects_invalid_identity(identity):
    with pytest.raises(ValidationError):
        authentication.generar_token_acceso(identity)


def test_token_validation_rejects_wrong_signature(monkeypatch):
    monkeypatch.setattr(authentication.settings, "JWT_SECRET_KEY", SECRET)
    monkeypatch.setattr(authentication.settings, "JWT_ALGORITHM", "HS256")
    token = jwt.encode(
        {
            "sub": "1",
            "rol": "cliente",
            "iat": datetime.now(UTC),
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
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


def test_get_current_user_returns_database_identity(monkeypatch):
    identity = {
        "usuario_id": 4,
        "email": "ana@example.com",
        "rol": "cliente",
        "cliente_id": 2,
        "empleado_id": None,
    }
    monkeypatch.setattr(
        dependencies,
        "validar_token_acceso",
        lambda _: {"sub": "4", "rol": "cliente"},
    )
    monkeypatch.setattr(dependencies, "ver_usuario", lambda user_id: identity)

    assert dependencies.get_current_user("token") == identity


def test_get_current_user_rejects_changed_role(monkeypatch):
    identity = {
        "usuario_id": 4,
        "email": "ana@example.com",
        "rol": "empleado",
        "cliente_id": None,
        "empleado_id": 2,
    }
    monkeypatch.setattr(
        dependencies,
        "validar_token_acceso",
        lambda _: {"sub": "4", "rol": "cliente"},
    )
    monkeypatch.setattr(dependencies, "ver_usuario", lambda _: identity)

    with pytest.raises(HTTPException) as error:
        dependencies.get_current_user("token")

    assert error.value.status_code == 401
    assert error.value.headers["WWW-Authenticate"] == "Bearer"


def test_get_current_user_maps_inconsistent_profile_to_internal_error(monkeypatch):
    identity = {
        "usuario_id": 4,
        "email": "ana@example.com",
        "rol": "cliente",
        "cliente_id": None,
        "empleado_id": None,
    }
    monkeypatch.setattr(
        dependencies,
        "validar_token_acceso",
        lambda _: {"sub": "4", "rol": "cliente"},
    )
    monkeypatch.setattr(dependencies, "ver_usuario", lambda _: identity)

    with pytest.raises(HTTPException) as error:
        dependencies.get_current_user("token")

    assert error.value.status_code == 500


def test_get_current_user_maps_database_error(monkeypatch):
    monkeypatch.setattr(
        dependencies,
        "validar_token_acceso",
        lambda _: {"sub": "4", "rol": "admin"},
    )

    def database_failure(_):
        raise DatabaseError("internal")

    monkeypatch.setattr(dependencies, "ver_usuario", database_failure)

    with pytest.raises(HTTPException) as error:
        dependencies.get_current_user("token")

    assert error.value.status_code == 500


def test_require_roles_rechaza_rol_no_autorizado():
    dependency = dependencies.require_roles("admin")
    with pytest.raises(HTTPException) as error:
        dependency({"rol": "cliente"})
    assert getattr(error.value, "status_code", None) == 403


def test_require_roles_rechaza_configuracion_desconocida():
    with pytest.raises(ValueError, match="Configuración de roles"):
        dependencies.require_roles("root")
