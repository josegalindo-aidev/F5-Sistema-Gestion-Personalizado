"""Reglas de negocio y errores de MySQL: excepción de dominio, rollback y cierre."""

from decimal import Decimal

import mysql.connector
import pytest

import restaurante.repositories.caja as caja_repo
import restaurante.repositories.clientes as clientes_repo
import restaurante.repositories.empleados as empleados_repo
import restaurante.repositories.menus as menus_repo
import restaurante.repositories.pagos as pagos_repo
import restaurante.repositories.platos as platos_repo
import restaurante.repositories.usuarios as usuarios_repo
from restaurante.core.exceptions import (
    ConflictError,
    DatabaseError,
    NotFoundError,
    ValidationError,
)

pytestmark = pytest.mark.unit


class FakeCursor:
    def __init__(self, rows, error):
        self.rows = iter(rows)
        self.error = error
        self.statements = []
        self.lastrowid = 70
        self.closed = False

    def execute(self, sql, params=None):
        self.statements.append(" ".join(sql.split()))
        if self.error is not None:
            raise self.error

    def fetchone(self):
        return next(self.rows)

    def fetchall(self):
        return []

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, rows=(), error=None):
        self.cursor_instance = FakeCursor(rows, error)
        self.commits = 0
        self.rollbacks = 0
        self.closed = False

    def cursor(self, **kwargs):
        return self.cursor_instance

    def start_transaction(self, **kwargs):
        pass

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.closed = True


def install(monkeypatch, funcion, **opciones):
    modulo = __import__(funcion.__module__, fromlist=["get_connection"])
    connection = FakeConnection(**opciones)
    monkeypatch.setattr(modulo, "get_connection", lambda: connection)
    if hasattr(modulo, "hash_password"):
        monkeypatch.setattr(modulo, "hash_password", lambda _: "hash")
    return connection


PERSONA = ("Ana", "Ejemplo", "ana@example.com", "clave-de-prueba-larga")


# --- Errores de MySQL --------------------------------------------------------

LECTURAS = [
    (clientes_repo.ver_clientes, ()),
    (clientes_repo.ver_cliente, (7,)),
    (empleados_repo.ver_empleados, ()),
    (empleados_repo.ver_empleado, (4,)),
    (platos_repo.ver_platos, ()),
    (platos_repo.ver_plato, (5,)),
    (menus_repo.ver_menus, ()),
    (menus_repo.ver_menu, (9,)),
    (pagos_repo.ver_pagos, ()),
    (pagos_repo.ver_pago, (41,)),
    (usuarios_repo.ver_usuarios, ()),
    (usuarios_repo.ver_usuario, (3,)),
    (usuarios_repo.ver_roles, ()),
    (caja_repo.cierre_caja, ("2026-12-16",)),
]


@pytest.mark.parametrize(("funcion", "args"), LECTURAS, ids=[f.__name__ for f, _ in LECTURAS])
def test_read_errors_are_translated_and_resources_closed(monkeypatch, funcion, args):
    connection = install(monkeypatch, funcion, error=mysql.connector.Error(msg="x", errno=2013))

    with pytest.raises(DatabaseError):
        funcion(*args)

    assert connection.cursor_instance.closed
    assert connection.closed


# Cada escritura con los códigos de MySQL que se traducen a un conflicto.
ESCRITURAS = [
    (clientes_repo.registrar_cliente, PERSONA, (1062,)),
    (clientes_repo.actualizar_cliente, (7, "Ana"), (1062,)),
    (clientes_repo.eliminar_cliente, (7,), (1451,)),
    (empleados_repo.registrar_empleado, PERSONA, (1062,)),
    (empleados_repo.actualizar_empleado, (4, "Ana"), (1062,)),
    (empleados_repo.eliminar_empleado, (4,), (1451,)),
    (platos_repo.crear_plato, ("Flan", "postre", "3.50"), ()),
    (platos_repo.actualizar_plato, (5, "Flan"), ()),
    (platos_repo.eliminar_plato, (5,), (1451,)),
    (menus_repo.crear_menu, ("Diario", 1, 2, 3, 4, "15.50"), ()),
    (menus_repo.actualizar_menu, (9, "Diario"), ()),
    (menus_repo.eliminar_menu, (9,), (1451,)),
    (pagos_repo.registrar_pago, (31, "tarjeta"), (1062, 1205, 1213)),
]


@pytest.mark.parametrize(
    ("funcion", "args", "errno", "esperado"),
    [
        pytest.param(funcion, args, errno, esperado, id=f"{funcion.__name__}-{errno}")
        for funcion, args, conflictos in ESCRITURAS
        for errno, esperado in [*((e, ConflictError) for e in conflictos), (2013, DatabaseError)]
    ],
)
def test_write_errors_are_translated_and_rolled_back(monkeypatch, funcion, args, errno, esperado):
    connection = install(monkeypatch, funcion, error=mysql.connector.Error(msg="x", errno=errno))

    with pytest.raises(esperado):
        funcion(*args)

    assert connection.commits == 0
    assert connection.rollbacks == 1
    assert connection.cursor_instance.closed
    assert connection.closed


# --- Reglas de negocio -------------------------------------------------------

PERSONA_ACTUAL = {"usuario_id": 12, "cliente_id": 7, "empleado_id": 4}
PLATOS = [
    {"plato_id": numero, "nombre_plato": tipo, "tipo": tipo, "disponible": 1}
    for numero, tipo in enumerate(("entrante", "principal", "postre", "bebida"), start=1)
]
AGOTADO = [PLATOS[0] | {"disponible": 0}, *PLATOS[1:]]
CAMBIADO = [PLATOS[0] | {"tipo": "postre"}, *PLATOS[1:]]
MENU = {
    "menu_id": 9,
    "nombre_menu": "Diario",
    "menu_precio": Decimal("15.50"),
    "menu_activo": 0,
    "entrante": 1,
    "principal": 2,
    "postre": 3,
    "bebida": 4,
}
NUEVO_MENU = ("Diario", 1, 2, 3, 4, "15.50")
PEDIDO = {"pedido_id": 31, "estado": "pendiente", "empleado_id": None}


def regla(funcion, args, filas, excepcion, mensaje, **kwargs):
    return pytest.param(
        funcion, args, kwargs, filas, excepcion, mensaje, id=f"{funcion.__name__}: {mensaje}"
    )


REGLAS = [
    regla(clientes_repo.ver_cliente, (7,), [None], NotFoundError, "Cliente no encontrado"),
    regla(clientes_repo.registrar_cliente, PERSONA, [None], DatabaseError, "rol cliente"),
    regla(clientes_repo.actualizar_cliente, (7, "Ana"), [None], NotFoundError, "no encontrado"),
    regla(clientes_repo.eliminar_cliente, (7,), [None], NotFoundError, "no encontrado"),
    regla(empleados_repo.registrar_empleado, PERSONA, [None], DatabaseError, "no está configurado"),
    regla(empleados_repo.eliminar_empleado, (4,), [None], DatabaseError, "rol admin"),
    regla(
        empleados_repo.eliminar_empleado,
        (4,),
        [{"rol_id": 3}, None],
        NotFoundError,
        "no encontrado",
    ),
    regla(
        empleados_repo.eliminar_empleado,
        (4,),
        [{"rol_id": 3}, PERSONA_ACTUAL, {"pedido_id": 31}],
        ConflictError,
        "pedidos asociados",
    ),
    regla(platos_repo.ver_plato, (5,), [None], NotFoundError, "no encontrado"),
    regla(platos_repo.actualizar_plato, (5, "Flan"), [None], NotFoundError, "no encontrado"),
    regla(platos_repo.eliminar_plato, (5,), [None], NotFoundError, "no encontrado"),
    regla(menus_repo.ver_menu, (9,), [None], NotFoundError, "no encontrado"),
    regla(menus_repo.crear_menu, NUEVO_MENU, CAMBIADO, ValidationError, "no corresponde"),
    regla(menus_repo.crear_menu, NUEVO_MENU, AGOTADO, ConflictError, "no está disponible"),
    regla(menus_repo.actualizar_menu, (9, "Nuevo"), [None], NotFoundError, "Menú no encontrado"),
    regla(menus_repo.actualizar_menu, (9, "Nuevo"), [MENU, None], NotFoundError, "Plato 1"),
    regla(
        menus_repo.actualizar_menu,
        (9, "Nuevo"),
        [MENU, *PLATOS, None],
        NotFoundError,
        "Menú no encontrado",
    ),
    regla(
        menus_repo.actualizar_menu,
        (9, "Nuevo"),
        [MENU, *PLATOS, MENU | {"entrante": 8}],
        ConflictError,
        "otro proceso",
    ),
    regla(
        menus_repo.actualizar_menu,
        (9,),
        [MENU, *CAMBIADO, MENU],
        ValidationError,
        "no corresponde",
        nombre_menu="Nuevo",
    ),
    regla(
        menus_repo.actualizar_menu,
        (9,),
        [MENU, *AGOTADO, MENU],
        ConflictError,
        "no está disponible",
        menu_activo=1,
    ),
    regla(
        menus_repo.actualizar_menu,
        (9,),
        [
            MENU,
            *PLATOS,
            PLATOS[0] | {"plato_id": 5},
            MENU,
            {"pedido_id": 31},
        ],
        ConflictError,
        "asociado a un pedido",
        entrante=5,
    ),
    regla(menus_repo.eliminar_menu, (9,), [None], NotFoundError, "no encontrado"),
    regla(pagos_repo.ver_pago, (41,), [None], NotFoundError, "Pago no encontrado"),
    regla(
        pagos_repo.registrar_pago, (31, "tarjeta"), [None], NotFoundError, "Pedido no encontrado"
    ),
    regla(
        pagos_repo.registrar_pago,
        (31, "tarjeta"),
        [PEDIDO | {"empleado_id": 4}],
        ConflictError,
        "empleado asignado",
    ),
    regla(usuarios_repo.ver_usuario, (3,), [None], NotFoundError, "no encontrado"),
]


@pytest.mark.parametrize(("funcion", "args", "kwargs", "filas", "excepcion", "mensaje"), REGLAS)
def test_business_rules_reject_without_writing(
    monkeypatch, funcion, args, kwargs, filas, excepcion, mensaje
):
    connection = install(monkeypatch, funcion, rows=filas)

    with pytest.raises(excepcion, match=mensaje):
        funcion(*args, **kwargs)

    assert connection.commits == 0
    assert not any(
        sql.startswith(("INSERT", "UPDATE", "DELETE"))
        for sql in connection.cursor_instance.statements
    )
    assert connection.cursor_instance.closed
    assert connection.closed
