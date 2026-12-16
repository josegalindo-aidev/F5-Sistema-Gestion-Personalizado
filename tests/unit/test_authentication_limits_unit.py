"""Límites de autenticación: entradas, configuración JWT y contenido del token."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest

import restaurante.core.authentication as authentication
from restaurante.core.exceptions import AuthenticationError, RestauranteError, ValidationError

pytestmark = pytest.mark.unit

SECRET = "clave-de-pruebas-larga-de-mas-de-32-caracteres"
IDENTIDAD = {"usuario_id": 4, "rol": "cliente"}


@pytest.fixture(autouse=True)
def configuracion_jwt(monkeypatch):
    monkeypatch.setattr(authentication.settings, "JWT_SECRET_KEY", SECRET)
    monkeypatch.setattr(authentication.settings, "JWT_ALGORITHM", "HS256")
    monkeypatch.setattr(authentication.settings, "JWT_ACCESS_TOKEN_EXPIRE_MINUTES", 30)


@pytest.mark.parametrize(
    ("email", "password"),
    [
        (None, "clave"),
        ("   ", "clave"),
        (f"{'x' * 250}@example.com", "clave"),
        ("ana@example.com", None),
        ("ana@example.com", "   "),
        ("ana@example.com", "x" * 129),
    ],
)
def test_login_rejects_invalid_input_before_connecting(monkeypatch, email, password):
    monkeypatch.setattr(
        authentication, "get_connection", lambda: pytest.fail("No debe conectar a MySQL.")
    )

    with pytest.raises(ValidationError):
        authentication.autenticar_usuario(email, password)


@pytest.mark.parametrize("password", [None, "   "])
def test_verify_password_rejects_empty_value(password):
    with pytest.raises(ValidationError):
        authentication.verify_password(password, "hash")


def test_verify_password_with_corrupt_hash_is_internal_error():
    with pytest.raises(RestauranteError):
        authentication.verify_password("una contraseña", "no-es-un-hash")


@pytest.mark.parametrize(
    ("ajuste", "valor"),
    [
        ("JWT_SECRET_KEY", None),
        ("JWT_SECRET_KEY", "corta"),
        ("JWT_SECRET_KEY", " " * 40),
        ("JWT_ALGORITHM", "none"),
        ("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", 0),
    ],
)
def test_token_is_not_issued_with_unsafe_settings(monkeypatch, ajuste, valor):
    monkeypatch.setattr(authentication.settings, ajuste, valor)

    with pytest.raises(RestauranteError):
        authentication.generar_token_acceso(IDENTIDAD)


@pytest.mark.parametrize(
    ("ajuste", "valor"), [("JWT_SECRET_KEY", "corta"), ("JWT_ALGORITHM", "none")]
)
def test_token_is_not_accepted_with_unsafe_settings(monkeypatch, ajuste, valor):
    token = authentication.generar_token_acceso(IDENTIDAD)
    monkeypatch.setattr(authentication.settings, ajuste, valor)

    with pytest.raises(RestauranteError):
        authentication.validar_token_acceso(token)


def firmar(**cambios):
    ahora = int(datetime.now(UTC).timestamp())
    payload = {"sub": "4", "rol": "cliente", "iat": ahora, "exp": ahora + 600} | cambios
    return jwt.encode(payload, SECRET, algorithm="HS256")


def test_well_formed_token_is_accepted():
    assert authentication.validar_token_acceso(firmar())["sub"] == "4"


@pytest.mark.parametrize(
    "cambios",
    [
        {"sub": "0"},
        {"sub": "abc"},
        {"sub": "1" * 21},
        {"rol": "root"},
        {"iat": 1.5},
    ],
    ids=["sub-cero", "sub-texto", "sub-largo", "rol-desconocido", "iat-decimal"],
)
def test_token_with_invalid_claims_is_rejected(cambios):
    with pytest.raises(AuthenticationError):
        authentication.validar_token_acceso(firmar(**cambios))


def test_expired_and_empty_tokens_are_rejected():
    pasado = int((datetime.now(UTC) - timedelta(hours=1)).timestamp())

    for token in (firmar(iat=pasado - 60, exp=pasado), "   ", None):
        with pytest.raises(AuthenticationError):
            authentication.validar_token_acceso(token)
