"""Pruebas de commit, rollback y limpieza de recursos en transacciones."""

from datetime import datetime
from decimal import Decimal

import pytest

import restaurante.repositories.menus as menus_repo
import restaurante.repositories.pagos as pagos_repo
import restaurante.repositories.pedidos as pedidos_repo
from restaurante.core.exceptions import ConflictError, NotFoundError

pytestmark = pytest.mark.unit


class ScriptedCursor:
    def __init__(self, rows):
        self.rows = iter(rows)
        self.statements = []
        self.lastrowid = None
        self.closed = False

    def execute(self, sql, params=None):
        self.statements.append((sql, params))
        if "INSERT INTO menus" in sql:
            self.lastrowid = 21
        elif "INSERT INTO pedidos" in sql:
            self.lastrowid = 31
        elif "INSERT INTO pagos" in sql:
            self.lastrowid = 41

    def executemany(self, sql, params):
        self.statements.append((sql, params))

    def fetchone(self):
        return next(self.rows)

    def fetchall(self):
        return []

    def close(self):
        self.closed = True


class ScriptedConnection:
    def __init__(self, rows):
        self.cursor_instance = ScriptedCursor(rows)
        self.commits = 0
        self.rollbacks = 0
        self.closed = False
        self.transactions = []

    def cursor(self, **kwargs):
        assert kwargs == {"dictionary": True}
        return self.cursor_instance

    def start_transaction(self, **kwargs):
        self.transactions.append(kwargs)

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        self.closed = True


def install_connection(monkeypatch, module, connection):
    monkeypatch.setattr(module, "get_connection", lambda: connection)


def test_create_menu_commits_and_closes_resources(monkeypatch):
    rows = [
        {"plato_id": 1, "nombre_plato": "Sopa", "tipo": "entrante", "disponible": 1},
        {"plato_id": 2, "nombre_plato": "Pasta", "tipo": "principal", "disponible": 1},
        {"plato_id": 3, "nombre_plato": "Flan", "tipo": "postre", "disponible": 1},
        {"plato_id": 4, "nombre_plato": "Agua", "tipo": "bebida", "disponible": 1},
    ]
    connection = ScriptedConnection(rows)
    install_connection(monkeypatch, menus_repo, connection)

    menu = menus_repo.crear_menu("Menú diario", 1, 2, 3, 4, "15.50", 1)

    assert menu["menu_id"] == 21
    assert menu["menu_precio"] == Decimal("15.50")
    assert menu["principal"]["nombre_plato"] == "Pasta"
    assert connection.commits == 1
    assert connection.rollbacks == 0
    assert connection.closed and connection.cursor_instance.closed


def test_create_menu_missing_component_rolls_back(monkeypatch):
    connection = ScriptedConnection([None])
    install_connection(monkeypatch, menus_repo, connection)

    with pytest.raises(NotFoundError):
        menus_repo.crear_menu("Menú", 1, 2, 3, 4, "15.50")

    assert connection.commits == 0
    assert connection.rollbacks == 1
    assert connection.closed and connection.cursor_instance.closed


def test_create_order_groups_lines_calculates_total_and_releases_lock(monkeypatch):
    fecha = datetime(2026, 12, 16, 12, 0)
    connection = ScriptedConnection(
        [
            {"bloqueo": 1},
            {"cliente_id": 9},
            {
                "menu_id": 5,
                "nombre_menu": "Comida",
                "menu_precio": Decimal("8.00"),
                "menu_activo": 1,
                "entrante_disponible": 1,
                "principal_disponible": 1,
                "postre_disponible": 1,
                "bebida_disponible": 1,
            },
            {"fecha": fecha},
            {"siguiente_numero": 3},
            {"liberado": 1},
        ]
    )
    install_connection(monkeypatch, pedidos_repo, connection)

    order = pedidos_repo.crear_pedido(
        9, [{"menu_id": 5, "cantidad": 1}, {"menu_id": 5, "cantidad": 2}]
    )

    assert order["pedido_id"] == 31
    assert order["importe"] == Decimal("24.00")
    assert order["detalles"][0]["cantidad"] == 3
    assert connection.transactions == [{"isolation_level": "READ COMMITTED"}]
    assert connection.commits == 1
    assert connection.rollbacks == 0
    assert connection.cursor_instance.statements[-1][0].count("RELEASE_LOCK") == 1
    assert connection.closed and connection.cursor_instance.closed


def test_unavailable_menu_rolls_back_and_releases_lock(monkeypatch):
    connection = ScriptedConnection(
        [
            {"bloqueo": 1},
            {"cliente_id": 9},
            {
                "menu_id": 5,
                "nombre_menu": "Comida",
                "menu_precio": Decimal("8.00"),
                "menu_activo": 0,
                "entrante_disponible": 1,
                "principal_disponible": 1,
                "postre_disponible": 1,
                "bebida_disponible": 1,
            },
            {"liberado": 1},
        ]
    )
    install_connection(monkeypatch, pedidos_repo, connection)

    with pytest.raises(ConflictError):
        pedidos_repo.crear_pedido(9, [{"menu_id": 5, "cantidad": 1}])

    assert connection.commits == 0
    assert connection.rollbacks == 1
    assert connection.cursor_instance.statements[-1][0].count("RELEASE_LOCK") == 1
    assert connection.closed and connection.cursor_instance.closed


def test_register_payment_commits_using_order_amount(monkeypatch):
    payment = {
        "pago_id": 41,
        "pedido_id": 31,
        "cliente_id": 9,
        "importe": Decimal("24.00"),
        "metodo_pago": "tarjeta",
        "fecha_pago": datetime(2026, 12, 16),
    }
    connection = ScriptedConnection(
        [
            {
                "pedido_id": 31,
                "cliente_id": 9,
                "empleado_id": None,
                "importe": Decimal("24.00"),
                "estado": "pendiente",
            },
            None,
            payment,
        ]
    )
    install_connection(monkeypatch, pagos_repo, connection)

    result = pagos_repo.registrar_pago(31, "tarjeta")

    insert_sql, insert_params = next(
        item for item in connection.cursor_instance.statements if "INSERT INTO pagos" in item[0]
    )
    assert result == payment
    assert insert_params == (31, Decimal("24.00"), "tarjeta")
    assert connection.commits == 1
    assert connection.rollbacks == 0
    assert connection.closed and connection.cursor_instance.closed


def test_register_payment_of_non_pending_order_rolls_back(monkeypatch):
    connection = ScriptedConnection(
        [
            {
                "pedido_id": 31,
                "cliente_id": 9,
                "empleado_id": None,
                "importe": Decimal("24.00"),
                "estado": "confirmado",
            }
        ]
    )
    install_connection(monkeypatch, pagos_repo, connection)

    with pytest.raises(ConflictError):
        pagos_repo.registrar_pago(31, "tarjeta")

    assert connection.commits == 0
    assert connection.rollbacks == 1
    assert connection.closed and connection.cursor_instance.closed
