"""Pruebas del adaptador de registro, sin acceso a MySQL."""

from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError as PydanticValidationError

from restaurante.api.routes import clientes


@pytest.fixture
def registro():
    return clientes.ClienteRegistro(
        nombre="Ana", apellido="Ejemplo", email="ana@example.com", password="clave-de-prueba-larga"
    )


def test_registro_llama_al_backend_y_devuelve_cliente(monkeypatch, registro):
    resultado = {
        "cliente_id": 1,
        "nombre": "Ana",
        "apellido": "Ejemplo",
        "email": "ana@example.com",
        "telefono": None,
    }
    backend = Mock(return_value=resultado)
    monkeypatch.setattr(clientes, "registrar_cliente", backend)

    assert clientes.crear_cliente(registro) == resultado
    backend.assert_called_once_with(
        nombre="Ana",
        apellido="Ejemplo",
        email="ana@example.com",
        password="clave-de-prueba-larga",
        telefono=None,
    )


@pytest.mark.parametrize(
    ("excepcion", "codigo"),
    [(clientes.ValidationError, 400), (clientes.ConflictError, 409), (clientes.DatabaseError, 500)],
)
def test_errores_del_backend_se_traducen_a_http(monkeypatch, registro, excepcion, codigo):
    monkeypatch.setattr(clientes, "registrar_cliente", Mock(side_effect=excepcion("error interno")))
    with pytest.raises(HTTPException) as capturado:
        clientes.crear_cliente(registro)
    assert capturado.value.status_code == codigo
    if codigo == 500:
        assert capturado.value.detail == "Error interno de base de datos."


def test_registro_no_admite_rol_enviado_por_el_cliente():
    with pytest.raises(PydanticValidationError):
        clientes.ClienteRegistro(
            nombre="Ana",
            apellido="Ejemplo",
            email="ana@example.com",
            password="clave-de-prueba-larga",
            rol="admin",
        )


def test_respuesta_no_expone_contrasenas():
    cliente = clientes.ClienteRegistrado.model_validate(
        {
            "cliente_id": 1,
            "nombre": "Ana",
            "apellido": "Ejemplo",
            "email": "ana@example.com",
            "password_hash": "hash-sensible",
        }
    )
    assert "password_hash" not in cliente.model_dump()
