"""Pruebas de commit, rollback y limpieza de recursos en transacciones."""

from datetime import date, datetime
from decimal import Decimal

import pytest

import restaurante.repositories.menus as menus_repo
import restaurante.repositories.pagos as pagos_repo
import restaurante.repositories.pedidos as pedidos_repo
import restaurante.repositories.platos as platos_repo
from restaurante.core.exceptions import ConflictError, NotFoundError

pytestmark = pytest.mark.unit


class ScriptedCursor:
    def __init__(self, rows, all_rows=None):
        self.rows = iter(rows)
        self.all_rows = [] if all_rows is None else all_rows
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
        elif "INSERT INTO platos" in sql:
            self.lastrowid = 51

    def executemany(self, sql, params):
        self.statements.append((sql, params))

    def fetchone(self):
        return next(self.rows)

    def fetchall(self):
        return self.all_rows

    def close(self):
        self.closed = True


class ScriptedConnection:
    def __init__(self, rows, all_rows=None):
        self.cursor_instance = ScriptedCursor(rows, all_rows=all_rows)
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


def menu_row(menu_id=9, name="Menú", active=0):
    row = {
        "menu_id": menu_id,
        "nombre_menu": name,
        "menu_precio": Decimal("15.50"),
        "menu_activo": active,
    }
    for category, plato_id in zip(
        ("entrante", "principal", "postre", "bebida"), (1, 2, 3, 4), strict=True
    ):
        row[category] = plato_id
        row[f"{category}_id"] = plato_id
        row[f"{category}_nombre"] = f"Plato {category}"
        row[f"{category}_disponible"] = 1
    return row


def menu_component_rows():
    return [
        {
            "plato_id": plato_id,
            "nombre_plato": f"Plato {category}",
            "tipo": category,
            "disponible": 1,
        }
        for category, plato_id in zip(
            ("entrante", "principal", "postre", "bebida"), (1, 2, 3, 4), strict=True
        )
    ]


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


def test_list_menus_maps_components_and_paginates(monkeypatch):
    connection = ScriptedConnection([{"total": 1}], all_rows=[menu_row(active=1)])
    install_connection(monkeypatch, menus_repo, connection)

    result = menus_repo.ver_menus(menu_activo=True, limit=4, offset=8)

    assert result["total"] == 1
    assert result["limit"] == 4 and result["offset"] == 8
    assert result["datos"][0]["entrante"] == {
        "plato_id": 1,
        "nombre_plato": "Plato entrante",
        "disponible": 1,
    }
    assert result["datos"][0]["bebida"]["nombre_plato"] == "Plato bebida"
    assert connection.cursor_instance.statements[0][1] == (1,)
    assert connection.cursor_instance.statements[1][1] == (1, 4, 8)
    assert connection.closed and connection.cursor_instance.closed


def test_get_menu_maps_all_component_categories(monkeypatch):
    connection = ScriptedConnection([menu_row(menu_id=12, active=1)])
    install_connection(monkeypatch, menus_repo, connection)

    result = menus_repo.ver_menu(12)

    assert result["menu_id"] == 12
    assert result["principal"] == {
        "plato_id": 2,
        "nombre_plato": "Plato principal",
        "disponible": 1,
    }
    assert result["postre"]["plato_id"] == 3
    assert connection.closed and connection.cursor_instance.closed


def test_update_menu_name_commits_with_locked_components(monkeypatch):
    initial = menu_row()
    updated = menu_row(name="Menú nuevo")
    connection = ScriptedConnection([initial, *menu_component_rows(), initial.copy(), updated])
    install_connection(monkeypatch, menus_repo, connection)

    result = menus_repo.actualizar_menu(9, nombre_menu=" Menú nuevo ")

    assert result["nombre_menu"] == "Menú nuevo"
    update_sql, update_params = next(
        item for item in connection.cursor_instance.statements if "UPDATE menus" in item[0]
    )
    assert "nombre_menu = %s" in update_sql
    assert update_params == ("Menú nuevo", 9)
    assert connection.commits == 1 and connection.rollbacks == 0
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


def test_list_payments_combines_identity_method_dates_and_pagination(monkeypatch):
    payment = {
        "pago_id": 41,
        "pedido_id": 31,
        "cliente_id": 9,
        "importe": Decimal("24.00"),
        "metodo_pago": "tarjeta",
        "fecha_pago": datetime(2026, 12, 16),
    }
    connection = ScriptedConnection([{"total": 1}], all_rows=[payment])
    install_connection(monkeypatch, pagos_repo, connection)

    result = pagos_repo.ver_pagos(
        pedido_id=31,
        cliente_id=9,
        metodo_pago="tarjeta",
        fecha_desde="2026-12-01",
        fecha_hasta="2026-12-31",
        limit=5,
        offset=10,
    )

    expected_filters = (
        31,
        9,
        "tarjeta",
        date(2026, 12, 1),
        date(2026, 12, 31),
    )
    assert result == {"total": 1, "limit": 5, "offset": 10, "datos": [payment]}
    assert connection.cursor_instance.statements[0][1] == expected_filters
    assert connection.cursor_instance.statements[1][1] == (*expected_filters, 5, 10)
    assert (
        "ORDER BY pg.fecha_pago DESC, pg.pago_id DESC"
        in (connection.cursor_instance.statements[1][0])
    )
    assert connection.closed and connection.cursor_instance.closed


def test_list_payments_without_results_returns_empty_list(monkeypatch):
    connection = ScriptedConnection([{"total": 0}])
    install_connection(monkeypatch, pagos_repo, connection)

    result = pagos_repo.ver_pagos()

    assert result == {"total": 0, "limit": 10, "offset": 0, "datos": []}
    assert connection.cursor_instance.statements[0][1] == ()
    assert connection.cursor_instance.statements[1][1] == (10, 0)
    assert connection.closed and connection.cursor_instance.closed


def test_register_payment_already_registered_rolls_back(monkeypatch):
    order = {
        "pedido_id": 31,
        "cliente_id": 9,
        "empleado_id": None,
        "importe": Decimal("24.00"),
        "estado": "pendiente",
    }
    connection = ScriptedConnection([order, {"pago_id": 41}])
    install_connection(monkeypatch, pagos_repo, connection)

    with pytest.raises(ConflictError, match="ya tiene un pago"):
        pagos_repo.registrar_pago(31, "tarjeta")

    assert connection.commits == 0 and connection.rollbacks == 1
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


def test_delete_menu_without_order_references_commits(monkeypatch):
    original = menu_row(menu_id=9, active=1)
    components = [
        {"plato_id": row["plato_id"], "nombre_plato": row["nombre_plato"], "disponible": 1}
        for row in menu_component_rows()
    ]
    connection = ScriptedConnection([original, None, *components])
    install_connection(monkeypatch, menus_repo, connection)

    result = menus_repo.eliminar_menu(9)

    assert result["menu_id"] == 9
    assert result["bebida"]["plato_id"] == 4
    assert any("DELETE FROM menus" in sql for sql, _ in connection.cursor_instance.statements)
    assert connection.commits == 1 and connection.rollbacks == 0
    assert connection.closed and connection.cursor_instance.closed


def test_delete_menu_referenced_by_order_rolls_back(monkeypatch):
    connection = ScriptedConnection([menu_row(), {"pedido_id": 30}])
    install_connection(monkeypatch, menus_repo, connection)

    with pytest.raises(ConflictError, match="asociado a un pedido"):
        menus_repo.eliminar_menu(9)

    assert not any("DELETE FROM menus" in sql for sql, _ in connection.cursor_instance.statements)
    assert connection.commits == 0 and connection.rollbacks == 1
    assert connection.closed and connection.cursor_instance.closed


def test_create_dish_returns_inserted_row_and_commits(monkeypatch):
    dish = {
        "plato_id": 51,
        "nombre_plato": "  Sopa del día  ",
        "tipo": "entrante",
        "precio": Decimal("4.25"),
        "disponible": 1,
    }
    connection = ScriptedConnection([dish])
    install_connection(monkeypatch, platos_repo, connection)

    result = platos_repo.crear_plato("  Sopa del día  ", "entrante", "4.25")

    assert result == dish
    assert connection.cursor_instance.statements[0][1] == (
        "Sopa del día",
        "entrante",
        Decimal("4.25"),
        1,
    )
    assert connection.commits == 1 and connection.rollbacks == 0
    assert connection.closed and connection.cursor_instance.closed


def test_deactivate_dish_deactivates_menus_atomically(monkeypatch):
    dish = {
        "plato_id": 6,
        "nombre_plato": "Sopa",
        "tipo": "entrante",
        "precio": Decimal("4.25"),
        "disponible": 0,
    }
    current = {**dish, "disponible": 1}
    connection = ScriptedConnection([current, dish])
    install_connection(monkeypatch, platos_repo, connection)

    result = platos_repo.actualizar_plato(6, disponible=False)

    assert result == dish
    assert any("UPDATE menus" in sql for sql, _ in connection.cursor_instance.statements)
    assert connection.commits == 1 and connection.rollbacks == 0
    assert connection.closed and connection.cursor_instance.closed


def test_change_dish_category_used_by_menu_rolls_back(monkeypatch):
    current = {
        "plato_id": 6,
        "nombre_plato": "Sopa",
        "tipo": "entrante",
        "precio": Decimal("4.25"),
        "disponible": 1,
    }
    connection = ScriptedConnection([current, {"total": 1}])
    install_connection(monkeypatch, platos_repo, connection)

    with pytest.raises(ConflictError, match="referenciado por un menú"):
        platos_repo.actualizar_plato(6, tipo="principal")

    assert connection.commits == 0 and connection.rollbacks == 1
    assert connection.closed and connection.cursor_instance.closed


def test_delete_unreferenced_dish_commits(monkeypatch):
    dish = {
        "plato_id": 6,
        "nombre_plato": "Sopa",
        "tipo": "entrante",
        "precio": Decimal("4.25"),
        "disponible": 1,
    }
    connection = ScriptedConnection([dish, {"total": 0}])
    install_connection(monkeypatch, platos_repo, connection)

    result = platos_repo.eliminar_plato(6)

    assert result == dish
    assert any("DELETE FROM platos" in sql for sql, _ in connection.cursor_instance.statements)
    assert connection.commits == 1 and connection.rollbacks == 0
    assert connection.closed and connection.cursor_instance.closed


def test_delete_dish_referenced_by_menu_rolls_back(monkeypatch):
    dish = {
        "plato_id": 6,
        "nombre_plato": "Sopa",
        "tipo": "entrante",
        "precio": Decimal("4.25"),
        "disponible": 1,
    }
    connection = ScriptedConnection([dish, {"total": 1}])
    install_connection(monkeypatch, platos_repo, connection)

    with pytest.raises(ConflictError, match="referenciado por un menú"):
        platos_repo.eliminar_plato(6)

    assert not any("DELETE FROM platos" in sql for sql, _ in connection.cursor_instance.statements)
    assert connection.commits == 0 and connection.rollbacks == 1
    assert connection.closed and connection.cursor_instance.closed


def test_claim_paid_order_assigns_employee_and_commits(monkeypatch):
    order = {
        "pedido_id": 31,
        "num_pedido": 3,
        "cliente_id": 9,
        "empleado_id": None,
        "fecha": datetime(2026, 12, 16, 12, 0),
        "importe": Decimal("24.00"),
        "estado": "confirmado",
    }
    connection = ScriptedConnection(
        [{"empleado_id": 12}, order.copy(), {"pago_id": 41, "importe": Decimal("24.00")}]
    )
    install_connection(monkeypatch, pedidos_repo, connection)

    result = pedidos_repo.reclamar_pedido(31, 12)

    assert result["empleado_id"] == 12
    assert result["estado"] == "confirmado"
    assert connection.cursor_instance.statements[-1][1] == (12, 31)
    assert connection.commits == 1 and connection.rollbacks == 0
    assert connection.closed and connection.cursor_instance.closed


def test_claim_order_without_matching_payment_rolls_back(monkeypatch):
    order = {
        "pedido_id": 31,
        "num_pedido": 3,
        "cliente_id": 9,
        "empleado_id": None,
        "fecha": datetime(2026, 12, 16, 12, 0),
        "importe": Decimal("24.00"),
        "estado": "confirmado",
    }
    connection = ScriptedConnection([{"empleado_id": 12}, order, None])
    install_connection(monkeypatch, pedidos_repo, connection)

    with pytest.raises(ConflictError, match="no tiene un pago"):
        pedidos_repo.reclamar_pedido(31, 12)

    assert connection.commits == 0 and connection.rollbacks == 1
    assert connection.closed and connection.cursor_instance.closed


def test_finalize_order_by_assigned_employee_commits(monkeypatch):
    order = {
        "pedido_id": 31,
        "num_pedido": 3,
        "cliente_id": 9,
        "empleado_id": 12,
        "fecha": datetime(2026, 12, 16, 12, 0),
        "importe": Decimal("24.00"),
        "estado": "confirmado",
    }
    connection = ScriptedConnection(
        [{"empleado_id": 12}, order, {"pago_id": 41, "importe": Decimal("24.00")}]
    )
    install_connection(monkeypatch, pedidos_repo, connection)

    result = pedidos_repo.finalizar_pedido(31, 12)

    assert result["estado"] == "finalizado"
    assert result["empleado_id"] == 12
    assert connection.commits == 1 and connection.rollbacks == 0
    assert connection.closed and connection.cursor_instance.closed


def test_finalize_order_rejects_another_employee_and_rolls_back(monkeypatch):
    order = {
        "pedido_id": 31,
        "num_pedido": 3,
        "cliente_id": 9,
        "empleado_id": 99,
        "fecha": datetime(2026, 12, 16, 12, 0),
        "importe": Decimal("24.00"),
        "estado": "confirmado",
    }
    connection = ScriptedConnection([{"empleado_id": 12}, order])
    install_connection(monkeypatch, pedidos_repo, connection)

    with pytest.raises(ConflictError, match="asignado a otro empleado"):
        pedidos_repo.finalizar_pedido(31, 12)

    assert connection.commits == 0 and connection.rollbacks == 1
    assert connection.closed and connection.cursor_instance.closed
