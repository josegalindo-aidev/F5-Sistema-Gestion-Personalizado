"""Un fallo al liberar recursos tras el commit no debe convertir el éxito en error."""

from decimal import Decimal

import mysql.connector
import pytest

import restaurante.repositories.clientes as clientes_repo
import restaurante.repositories.empleados as empleados_repo
import restaurante.repositories.menus as menus_repo
import restaurante.repositories.pagos as pagos_repo
import restaurante.repositories.pedidos as pedidos_repo
import restaurante.repositories.platos as platos_repo

pytestmark = pytest.mark.unit


class FakeCursor:
    def __init__(self, rows):
        self.rows = iter(rows)
        self.lastrowid = 70

    def execute(self, sql, params=None):
        pass

    def fetchone(self):
        return next(self.rows)

    def fetchall(self):
        return []

    def close(self):
        pass


class FakeConnection:
    def __init__(self, rows):
        self.cursor_instance = FakeCursor(rows)
        self.commits = 0
        self.rollbacks = 0

    def cursor(self, **kwargs):
        return self.cursor_instance

    def start_transaction(self, **kwargs):
        pass

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        pass


PERSONA = {
    "nombre": "Ana",
    "apellido": "Pérez",
    "telefono": None,
    "email": "ana@example.com",
    "usuario_id": 12,
}
CLIENTE = PERSONA | {"cliente_id": 7}
EMPLEADO = PERSONA | {"empleado_id": 12, "rol": "empleado"}
NUEVA_PERSONA = ("Ana", "Pérez", "ana@example.com", "password-larga-de-prueba")

PEDIDO = {
    "pedido_id": 31,
    "cliente_id": 9,
    "empleado_id": None,
    "importe": Decimal("24.00"),
    "estado": "pendiente",
}
CONFIRMADO = PEDIDO | {"estado": "confirmado"}
PAGO = {"pago_id": 41, "importe": Decimal("24.00")}

PLATOS = [
    {"plato_id": plato_id, "nombre_plato": tipo, "tipo": tipo, "disponible": 1}
    for plato_id, tipo in enumerate(("entrante", "principal", "postre", "bebida"), start=1)
]
PLATO = PLATOS[0] | {"precio": Decimal("4.25")}
MENU = {
    "menu_id": 9,
    "nombre_menu": "Menú",
    "menu_precio": Decimal("15.50"),
    "menu_activo": 0,
    "entrante": 1,
    "principal": 2,
    "postre": 3,
    "bebida": 4,
}


# Cada caso: repositorio, función, argumentos y filas que devuelve MySQL.
CASOS = [
    (clientes_repo, "registrar_cliente", NUEVA_PERSONA, [{"rol_id": 1}, None]),
    (clientes_repo, "actualizar_cliente", (7, "Ana"), [CLIENTE, CLIENTE]),
    (clientes_repo, "eliminar_cliente", (7,), [CLIENTE, None]),
    (empleados_repo, "registrar_empleado", NUEVA_PERSONA, [{"rol_id": 2}, None]),
    (empleados_repo, "actualizar_empleado", (12, "Ana"), [EMPLEADO, EMPLEADO]),
    (empleados_repo, "eliminar_empleado", (12,), [{"rol_id": 3}, EMPLEADO, None]),
    (platos_repo, "crear_plato", ("Sopa", "entrante", "4.25"), [PLATO]),
    (platos_repo, "actualizar_plato", (1, "Crema"), [PLATO, PLATO]),
    (platos_repo, "eliminar_plato", (1,), [PLATO, {"total": 0}]),
    (menus_repo, "crear_menu", ("Menú", 1, 2, 3, 4, "15.50"), PLATOS),
    (menus_repo, "actualizar_menu", (9, "Nuevo"), [MENU, *PLATOS, MENU, MENU]),
    (menus_repo, "eliminar_menu", (9,), [MENU, None, *PLATOS]),
    (pedidos_repo, "eliminar_pedido", (31,), [PEDIDO, None]),
    (pedidos_repo, "reclamar_pedido", (31, 12), [EMPLEADO, CONFIRMADO, PAGO]),
    (
        pedidos_repo,
        "finalizar_pedido",
        (31, 12),
        [EMPLEADO, CONFIRMADO | {"empleado_id": 12}, PAGO],
    ),
    (pagos_repo, "registrar_pago", (31, "tarjeta"), [PEDIDO, None, PAGO]),
]


@pytest.mark.parametrize("recurso", ["cursor", "conexion"])
@pytest.mark.parametrize(
    ("repo", "funcion", "args", "rows"), CASOS, ids=[caso[1] for caso in CASOS]
)
def test_returns_result_when_close_fails_after_commit(
    monkeypatch, caplog, repo, funcion, args, rows, recurso
):
    # Las filas se copian porque algunas funciones modifican la que reciben.
    connection = FakeConnection([None if row is None else dict(row) for row in rows])
    monkeypatch.setattr(repo, "get_connection", lambda: connection)
    if hasattr(repo, "hash_password"):
        monkeypatch.setattr(repo, "hash_password", lambda _: "hash")

    intentos = []

    def broken_close():
        intentos.append(recurso)
        raise mysql.connector.Error(msg="fallo simulado", errno=2013)

    target = connection.cursor_instance if recurso == "cursor" else connection
    monkeypatch.setattr(target, "close", broken_close)
    closed = []
    if recurso == "cursor":
        monkeypatch.setattr(connection, "close", lambda: closed.append(True))

    result = getattr(repo, funcion)(*args)

    assert result
    assert connection.commits == 1
    assert connection.rollbacks == 0
    assert intentos == [recurso]
    assert "No se ha podido cerrar" in caplog.text
    if recurso == "cursor":
        assert closed == [True]
