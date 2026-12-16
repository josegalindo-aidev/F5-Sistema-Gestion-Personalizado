"""Consultas, reglas de negocio y manejo de errores del repositorio de pedidos."""

from datetime import date, datetime
from decimal import Decimal

import mysql.connector
import pytest

import restaurante.repositories.pedidos as pedidos_repo
from restaurante.core.exceptions import (
    ConflictError,
    DatabaseError,
    NotFoundError,
    ValidationError,
)

pytestmark = pytest.mark.unit

LOCKED = {"bloqueo": 1}
CUSTOMER = {"cliente_id": 9}
EMPLOYEE = {"empleado_id": 12}
NOW = {"fecha": datetime(2026, 12, 16, 13, 30)}


class FakeCursor:
    def __init__(self, rows=(), all_rows=(), fail_on=None, error=None):
        self.rows = iter(rows)
        self.all_rows = list(all_rows)
        self.fail_on = fail_on
        self.error = error
        self.statements = []
        self.lastrowid = 31
        self.closed = False

    def execute(self, sql, params=None):
        normalized = " ".join(sql.split())
        self.statements.append((normalized, params))
        if self.fail_on and self.fail_on in normalized:
            raise self.error

    def executemany(self, sql, params):
        self.execute(sql, params)

    def fetchone(self):
        return next(self.rows)

    def fetchall(self):
        return self.all_rows

    def close(self):
        self.closed = True

    def ran(self, fragment):
        return any(fragment in sql for sql, _ in self.statements)


class FakeConnection:
    def __init__(self, cursor):
        self.cursor_instance = cursor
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


def install(monkeypatch, *rows, **cursor_options):
    connection = FakeConnection(FakeCursor(rows, **cursor_options))
    monkeypatch.setattr(pedidos_repo, "get_connection", lambda: connection)
    return connection


def mysql_error(errno):
    return mysql.connector.Error(msg="fallo simulado", errno=errno)


def order(**changes):
    return {
        "pedido_id": 31,
        "num_pedido": 3,
        "cliente_id": 9,
        "empleado_id": None,
        "fecha": NOW["fecha"],
        "importe": Decimal("31.00"),
        "estado": "pendiente",
    } | changes


def menu(**changes):
    return {
        "menu_id": 5,
        "nombre_menu": "Menú del día",
        "menu_precio": Decimal("15.50"),
        "menu_activo": 1,
        "entrante_disponible": 1,
        "principal_disponible": 1,
        "postre_disponible": 1,
        "bebida_disponible": 1,
    } | changes


def assert_rolled_back(connection):
    assert connection.commits == 0
    assert connection.rollbacks == 1
    assert connection.cursor_instance.closed
    assert connection.closed


# --- Validación de entradas -------------------------------------------------


@pytest.mark.parametrize(
    "call",
    [
        lambda: pedidos_repo.ver_pedidos(limit=101),
        lambda: pedidos_repo.ver_pedidos(offset=-1),
        lambda: pedidos_repo.ver_pedidos(cliente_id=0),
        lambda: pedidos_repo.ver_pedidos(empleado_id=True),
        lambda: pedidos_repo.ver_pedidos(estado="cancelado"),
        lambda: pedidos_repo.ver_pedidos(fecha=date(2026, 12, 16)),
        lambda: pedidos_repo.ver_pedidos(fecha="16/12/2026"),
        lambda: pedidos_repo.ver_pedidos(fecha="20261216"),
        lambda: pedidos_repo.ver_pedidos(sin_asignar="si"),
        lambda: pedidos_repo.ver_pedidos(empleado_id=1, sin_asignar=True),
        lambda: pedidos_repo.ver_pedido(0),
        lambda: pedidos_repo.eliminar_pedido("31"),
        lambda: pedidos_repo.reclamar_pedido(31, 0),
        lambda: pedidos_repo.finalizar_pedido(-1, 12),
        lambda: pedidos_repo.crear_pedido(0, [{"menu_id": 5, "cantidad": 1}]),
        lambda: pedidos_repo.crear_pedido(9, ["menu"]),
        lambda: pedidos_repo.crear_pedido(9, [{"menu_id": 0, "cantidad": 1}]),
        lambda: pedidos_repo.crear_pedido(9, [{"menu_id": 5, "cantidad": 2147483648}]),
    ],
)
def test_invalid_input_is_rejected_before_connecting(monkeypatch, call):
    monkeypatch.setattr(
        pedidos_repo, "get_connection", lambda: pytest.fail("No debe conectar a MySQL.")
    )

    with pytest.raises(ValidationError):
        call()


# --- Consultas ---------------------------------------------------------------


def test_list_combines_filters_as_parameters(monkeypatch):
    connection = install(monkeypatch, {"total": 1}, all_rows=[order()])

    result = pedidos_repo.ver_pedidos(
        cliente_id=9, estado="pendiente", fecha="2026-12-16", sin_asignar=True, limit=5, offset=10
    )

    assert result == {"total": 1, "limit": 5, "offset": 10, "datos": [order()]}
    count, page = connection.cursor_instance.statements
    filters = (9, "pendiente", date(2026, 12, 16))
    assert count[1] == filters
    assert page[1] == (*filters, 5, 10)
    assert "p.empleado_id IS NULL" in count[0]
    assert "ORDER BY p.fecha DESC" in page[0]
    assert connection.closed


def test_list_without_filters_has_no_where_clause(monkeypatch):
    connection = install(monkeypatch, {"total": 0})

    assert pedidos_repo.ver_pedidos()["datos"] == []
    assert not connection.cursor_instance.ran("WHERE")


def test_detail_includes_order_lines(monkeypatch):
    lines = [{"menu_id": 5, "cantidad": 2}]
    connection = install(monkeypatch, order(), all_rows=lines)

    assert pedidos_repo.ver_pedido(31)["detalles"] == lines
    assert connection.commits == 1
    assert connection.closed


def test_detail_of_missing_order(monkeypatch):
    connection = install(monkeypatch, None)

    with pytest.raises(NotFoundError):
        pedidos_repo.ver_pedido(31)

    assert_rolled_back(connection)


# --- Creación ----------------------------------------------------------------


@pytest.mark.parametrize(("lock", "expected"), [(0, ConflictError), (None, DatabaseError)])
def test_create_without_lock_writes_nothing(monkeypatch, lock, expected):
    connection = install(monkeypatch, {"bloqueo": lock})

    with pytest.raises(expected):
        pedidos_repo.crear_pedido(9, [{"menu_id": 5, "cantidad": 1}])

    assert_rolled_back(connection)
    assert not connection.cursor_instance.ran("RELEASE_LOCK")


@pytest.mark.parametrize(
    ("rows", "expected", "message"),
    [
        ([None], NotFoundError, "Cliente"),
        ([CUSTOMER, None], NotFoundError, "Menú 5"),
        ([CUSTOMER, menu(menu_activo=0)], ConflictError, "no está activo"),
        ([CUSTOMER, menu(postre_disponible=0)], ConflictError, "no disponibles"),
        ([CUSTOMER, menu(menu_precio=Decimal("0.00"))], ValidationError, "importe"),
        ([CUSTOMER, menu(menu_precio=Decimal("100000000.00"))], ValidationError, "importe"),
    ],
)
def test_create_business_rules_roll_back_and_release_lock(monkeypatch, rows, expected, message):
    connection = install(monkeypatch, LOCKED, *rows, {"liberado": 1})

    with pytest.raises(expected, match=message):
        pedidos_repo.crear_pedido(9, [{"menu_id": 5, "cantidad": 1}])

    assert_rolled_back(connection)
    assert not connection.cursor_instance.ran("INSERT")
    assert connection.cursor_instance.ran("RELEASE_LOCK")


@pytest.mark.parametrize(
    ("errno", "expected"),
    [(1062, ConflictError), (1205, ConflictError), (1213, ConflictError), (2013, DatabaseError)],
)
def test_create_translates_mysql_errors(monkeypatch, errno, expected):
    connection = install(
        monkeypatch,
        LOCKED,
        CUSTOMER,
        menu(),
        NOW,
        {"siguiente_numero": 4},
        {"liberado": 1},
        fail_on="INSERT INTO pedido_menu",
        error=mysql_error(errno),
    )

    with pytest.raises(expected):
        pedidos_repo.crear_pedido(9, [{"menu_id": 5, "cantidad": 1}])

    assert_rolled_back(connection)
    assert connection.cursor_instance.ran("RELEASE_LOCK")


@pytest.mark.parametrize("failing_step", ["RELEASE_LOCK", "close"])
def test_create_returns_order_when_cleanup_fails_after_commit(monkeypatch, caplog, failing_step):
    connection = install(
        monkeypatch,
        LOCKED,
        CUSTOMER,
        menu(),
        NOW,
        {"siguiente_numero": 4},
        {"liberado": 1},
        fail_on="RELEASE_LOCK" if failing_step == "RELEASE_LOCK" else None,
        error=mysql_error(2013),
    )
    if failing_step == "close":

        def broken_close():
            raise mysql_error(2013)

        monkeypatch.setattr(connection, "close", broken_close)

    created = pedidos_repo.crear_pedido(9, [{"menu_id": 5, "cantidad": 2}])

    assert created["pedido_id"] == 31
    assert created["importe"] == Decimal("31.00")
    assert connection.commits == 1
    assert connection.rollbacks == 0
    assert "No se ha podido" in caplog.text


# --- Eliminación -------------------------------------------------------------


def test_delete_pending_order_removes_lines_before_header(monkeypatch):
    lines = [{"menu_id": 5, "cantidad": 2}]
    connection = install(monkeypatch, order(), None, all_rows=lines)

    assert pedidos_repo.eliminar_pedido(31)["detalles"] == lines

    deletes = [s for s, _ in connection.cursor_instance.statements if s.startswith("DELETE")]
    assert deletes == [
        "DELETE FROM pedido_menu WHERE pedido_id = %s",
        "DELETE FROM pedidos WHERE pedido_id = %s",
    ]
    assert connection.commits == 1


@pytest.mark.parametrize(
    ("rows", "expected", "message"),
    [
        ([None], NotFoundError, "no encontrado"),
        ([order(estado="confirmado")], ConflictError, "pendientes"),
        ([order(empleado_id=12)], ConflictError, "empleado asignado"),
        ([order(), {"pago_id": 41}], ConflictError, "pagado"),
    ],
)
def test_delete_rules_roll_back(monkeypatch, rows, expected, message):
    connection = install(monkeypatch, *rows)

    with pytest.raises(expected, match=message):
        pedidos_repo.eliminar_pedido(31)

    assert_rolled_back(connection)
    assert not connection.cursor_instance.ran("DELETE")


# --- Reclamar y finalizar ----------------------------------------------------


@pytest.mark.parametrize(
    ("function", "rows", "expected", "message"),
    [
        ("reclamar_pedido", [None], NotFoundError, "Empleado"),
        ("reclamar_pedido", [EMPLOYEE, None], NotFoundError, "Pedido"),
        ("reclamar_pedido", [EMPLOYEE, order()], ConflictError, "confirmados"),
        (
            "reclamar_pedido",
            [EMPLOYEE, order(estado="confirmado", empleado_id=7)],
            ConflictError,
            "ya tiene",
        ),
        (
            "reclamar_pedido",
            [EMPLOYEE, order(estado="confirmado"), {"importe": Decimal("1.00")}],
            ConflictError,
            "no coincide",
        ),
        ("finalizar_pedido", [None], NotFoundError, "Empleado"),
        ("finalizar_pedido", [EMPLOYEE, None], NotFoundError, "Pedido"),
        ("finalizar_pedido", [EMPLOYEE, order(estado="finalizado")], ConflictError, "confirmados"),
        ("finalizar_pedido", [EMPLOYEE, order(estado="confirmado")], ConflictError, "todavía"),
        (
            "finalizar_pedido",
            [EMPLOYEE, order(estado="confirmado", empleado_id=12), None],
            ConflictError,
            "no tiene un pago",
        ),
        (
            "finalizar_pedido",
            [EMPLOYEE, order(estado="confirmado", empleado_id=12), {"importe": Decimal("1.00")}],
            ConflictError,
            "no coincide",
        ),
    ],
)
def test_claim_and_finish_rules_roll_back(monkeypatch, function, rows, expected, message):
    connection = install(monkeypatch, *rows)

    with pytest.raises(expected, match=message):
        getattr(pedidos_repo, function)(31, 12)

    assert_rolled_back(connection)
    assert not connection.cursor_instance.ran("UPDATE pedidos")


# --- Errores de MySQL comunes ------------------------------------------------


@pytest.mark.parametrize(
    ("function", "args", "errno", "expected"),
    [
        ("ver_pedido", (31,), 2013, DatabaseError),
        ("eliminar_pedido", (31,), 1451, ConflictError),
        ("eliminar_pedido", (31,), 1213, ConflictError),
        ("eliminar_pedido", (31,), 2013, DatabaseError),
        ("reclamar_pedido", (31, 12), 1205, ConflictError),
        ("reclamar_pedido", (31, 12), 2013, DatabaseError),
        ("finalizar_pedido", (31, 12), 1213, ConflictError),
        ("finalizar_pedido", (31, 12), 2013, DatabaseError),
    ],
)
def test_mysql_errors_are_translated_and_rolled_back(monkeypatch, function, args, errno, expected):
    connection = install(monkeypatch, fail_on="SELECT", error=mysql_error(errno))

    with pytest.raises(expected):
        getattr(pedidos_repo, function)(*args)

    assert_rolled_back(connection)


def test_list_translates_mysql_error_and_closes(monkeypatch):
    connection = install(monkeypatch, fail_on="SELECT", error=mysql_error(2013))

    with pytest.raises(DatabaseError):
        pedidos_repo.ver_pedidos()

    assert connection.cursor_instance.closed
    assert connection.closed
