"""Base desechable y sesiones reales para las pruebas de procesos de negocio.

Estas pruebas BORRAN todas las tablas. Solo se ejecutan cuando
PRUEBAS_BD_DESECHABLE=1 declara que la base configurada se puede destruir.
"""

import os
from pathlib import Path

import mysql.connector
import pytest
from fastapi.testclient import TestClient

from restaurante.core.config import settings
from restaurante.main import app
from restaurante.repositories.empleados import registrar_empleado

SEMILLA = Path(__file__).resolve().parents[3] / "database" / "seed.sql"
# En orden de dependencia: primero las tablas que referencian a otras.
TABLAS = (
    "pagos",
    "pedido_menu",
    "pedidos",
    "usuarios",
    "clientes",
    "empleados",
    "menus",
    "platos",
    "roles",
)
CLAVE = "clave-de-integracion-segura"


def conectar():
    """Abre una conexión propia, ajena al pool de la aplicación."""

    return mysql.connector.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
        charset="utf8mb4",
    )


def consultar(sql):
    """Lee el estado real de la base, sin pasar por la aplicación."""

    conexion = conectar()

    try:
        cursor = conexion.cursor()
        cursor.execute(sql)

        return cursor.fetchall()
    finally:
        conexion.close()


def ejecutar_sql(*sentencias):
    """Ejecuta y confirma sentencias con una conexión propia."""

    conexion = conectar()

    try:
        cursor = conexion.cursor()

        for sentencia in sentencias:
            cursor.execute(sentencia)

            while cursor.nextset():
                pass

        conexion.commit()
    finally:
        conexion.close()


def restaurar_semilla():
    # La base ya está elegida en la conexión: se omite el USE del guion.
    semilla = "\n".join(
        linea
        for linea in SEMILLA.read_text(encoding="utf-8").splitlines()
        if not linea.startswith(("--", "USE "))
    )
    # TRUNCATE reinicia los identificadores; exige desactivar las claves ajenas.
    ejecutar_sql(
        "SET FOREIGN_KEY_CHECKS = 0",
        *[f"TRUNCATE TABLE {tabla}" for tabla in TABLAS],
        "SET FOREIGN_KEY_CHECKS = 1",
        semilla,
    )


@pytest.fixture
def base_limpia():
    if os.getenv("PRUEBAS_BD_DESECHABLE") != "1":
        pytest.skip("Borra datos: requiere una base desechable (PRUEBAS_BD_DESECHABLE=1).")

    restaurar_semilla()
    yield
    restaurar_semilla()


@pytest.fixture
def client(base_limpia, monkeypatch):
    monkeypatch.setattr(settings, "JWT_SECRET_KEY", "secreto-de-integracion-de-mas-de-32-bytes")

    with TestClient(app) as test_client:
        yield test_client


def iniciar_sesion(client, email):
    respuesta = client.post("/auth/login", data={"username": email, "password": CLAVE})
    assert respuesta.status_code == 200, respuesta.text

    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}


def alta_cliente(client, email):
    respuesta = client.post(
        "/clientes",
        json={"nombre": "Ana", "apellido": "Cliente", "email": email, "password": CLAVE},
    )
    assert respuesta.status_code == 201, respuesta.text

    return respuesta.json()["cliente_id"], iniciar_sesion(client, email)


@pytest.fixture
def admin(client):
    # El primer administrador no puede crearse por la API: exige una sesión de administrador.
    registrar_empleado("Alba", "Admin", "admin@example.com", CLAVE, rol="admin")

    return iniciar_sesion(client, "admin@example.com")


@pytest.fixture
def empleado(client, admin):
    respuesta = client.post(
        "/empleados",
        headers=admin,
        json={"nombre": "Eva", "apellido": "Sala", "email": "eva@example.com", "password": CLAVE},
    )
    assert respuesta.status_code == 201, respuesta.text

    return respuesta.json()["empleado_id"], iniciar_sesion(client, "eva@example.com")


@pytest.fixture
def cliente(client):
    return alta_cliente(client, "ana@example.com")
