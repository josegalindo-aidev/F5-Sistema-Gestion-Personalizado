"""Registro de actividad: destinos, peticiones y errores del servidor."""

import logging

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from restaurante.api.request_logging import registrar_peticiones
from restaurante.core.logging_config import configurar_logging

pytestmark = pytest.mark.unit


@pytest.fixture
def carpeta(tmp_path):
    configurar_logging(str(tmp_path / "log"), "INFO")
    yield tmp_path / "log"
    configurar_logging()


@pytest.fixture
def cliente():
    app = FastAPI()
    registrar_peticiones(app)

    @app.get("/bien")
    def bien():
        return {}

    @app.get("/fallo")
    def fallo():
        try:
            raise RuntimeError("causa interna")
        except RuntimeError:
            raise HTTPException(500, "Error interno") from None

    @app.get("/roto")
    def roto():
        raise ValueError("sin controlar")

    return TestClient(app, raise_server_exceptions=False)


def leer(carpeta):
    return (carpeta / "app.log").read_text(encoding="utf-8")


def test_registra_la_peticion_sin_parametros_de_consulta(carpeta, cliente):
    cliente.get("/bien?email=persona@example.test")

    registro = leer(carpeta)
    assert "INFO restaurante.api.request_logging: GET /bien -> 200" in registro
    assert "persona@example.test" not in registro


def test_un_error_del_cliente_queda_como_aviso(carpeta, cliente):
    cliente.get("/no-existe")

    assert "WARNING restaurante.api.request_logging: GET /no-existe -> 404" in leer(carpeta)


def test_un_500_guarda_la_causa_sin_mostrarla_al_cliente(carpeta, cliente):
    respuesta = cliente.get("/fallo")

    assert respuesta.status_code == 500
    assert respuesta.json() == {"detail": "Error interno"}
    assert "RuntimeError: causa interna" in leer(carpeta)


def test_un_error_no_controlado_queda_registrado(carpeta, cliente):
    assert cliente.get("/roto").status_code == 500

    assert "ValueError: sin controlar" in leer(carpeta)


def test_configurar_dos_veces_no_duplica_destinos(carpeta):
    logger = configurar_logging(str(carpeta), "INFO")

    assert len(logger.handlers) == 2


def test_un_nivel_no_valido_usa_el_nivel_por_defecto(carpeta):
    assert configurar_logging(str(carpeta), "inventado").level == logging.INFO


def test_sin_permiso_de_escritura_sigue_en_consola(carpeta, tmp_path):
    ocupado = tmp_path / "es_un_archivo"
    ocupado.write_text("")

    logger = configurar_logging(str(ocupado), "INFO")

    assert len(logger.handlers) == 1
