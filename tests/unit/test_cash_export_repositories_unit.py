"""Pruebas del cierre de caja y exportaciones CSV."""

from datetime import date

import mysql.connector
import pytest

import restaurante.repositories.caja as caja_repo
import restaurante.repositories.exportacion as export_repo
from restaurante.core.exceptions import DatabaseError, ValidationError

pytestmark = pytest.mark.unit


class CursorFake:
    def __init__(self, rows=(), error=False):
        self.rows = iter(rows)
        self.error = error
        self.statements = []
        self.closed = False

    def execute(self, sql, params=None):
        self.statements.append((sql, params))
        if self.error:
            raise mysql.connector.Error("simulated database failure")

    def fetchone(self):
        return next(self.rows)

    def close(self):
        self.closed = True


class ConnectionFake:
    def __init__(self, cursor):
        self.cursor_fake = cursor
        self.closed = False

    def cursor(self, **kwargs):
        assert kwargs == {"dictionary": True}
        return self.cursor_fake

    def close(self):
        self.closed = True


def test_cash_close_uses_requested_date_and_returns_summary(monkeypatch):
    summary = {
        "total_ingresos": 32.5,
        "total_efectivo": 10.0,
        "total_tarjeta": 22.5,
        "total_pagos": 3,
        "pagos_efectivo": 1,
        "pagos_tarjeta": 2,
    }
    cursor = CursorFake([summary])
    connection = ConnectionFake(cursor)
    monkeypatch.setattr(caja_repo, "get_connection", lambda: connection)

    result = caja_repo.cierre_caja("2026-12-16")

    assert result == {"fecha": "2026-12-16", **summary}
    assert cursor.statements[0][1] == (date(2026, 12, 16),)
    assert cursor.closed and connection.closed


def test_cash_close_uses_database_date_when_omitted(monkeypatch):
    today = date(2026, 12, 16)
    summary = {
        "total_ingresos": 0,
        "total_efectivo": 0,
        "total_tarjeta": 0,
        "total_pagos": 0,
        "pagos_efectivo": 0,
        "pagos_tarjeta": 0,
    }
    cursor = CursorFake([{"fecha": today}, summary])
    connection = ConnectionFake(cursor)
    monkeypatch.setattr(caja_repo, "get_connection", lambda: connection)

    result = caja_repo.cierre_caja()

    assert result == {"fecha": today.isoformat(), **summary}
    assert len(cursor.statements) == 2
    assert cursor.statements[1][1] == (today,)
    assert cursor.closed and connection.closed


@pytest.mark.parametrize("invalid_date", ["2026-02-30", "16-12-2026", "2026-1-2", 20261216])
def test_cash_close_rejects_invalid_date_before_connecting(monkeypatch, invalid_date):
    monkeypatch.setattr(
        caja_repo,
        "get_connection",
        lambda: pytest.fail("No se debe abrir conexión con una fecha inválida."),
    )

    with pytest.raises(ValidationError):
        caja_repo.cierre_caja(invalid_date)


def test_cash_close_translates_database_error(monkeypatch):
    cursor = CursorFake(error=True)
    connection = ConnectionFake(cursor)
    monkeypatch.setattr(caja_repo, "get_connection", lambda: connection)

    with pytest.raises(DatabaseError):
        caja_repo.cierre_caja("2026-12-16")

    assert cursor.closed and connection.closed


def test_export_orders_reads_multiple_pages_and_serializes_optional_fields(monkeypatch):
    first_page = [
        {
            "pedido_id": index,
            "num_pedido": index,
            "cliente_id": 8,
            "empleado_id": None,
            "fecha": "2026-12-16",
            "importe": "12.50",
            "estado": "pendiente",
        }
        for index in range(1, 101)
    ]
    second_page = [
        {
            "pedido_id": 101,
            "num_pedido": 101,
            "cliente_id": 8,
            "empleado_id": 2,
            "fecha": "2026-12-16",
            "importe": "8.00",
            "estado": "confirmado",
        }
    ]
    calls = []

    def list_orders(**kwargs):
        calls.append(kwargs)
        return {
            "total": 101,
            "datos": first_page if kwargs["offset"] == 0 else second_page,
        }

    monkeypatch.setattr(export_repo, "ver_pedidos", list_orders)

    csv_content = export_repo.exportar_pedidos(cliente_id=8, estado="pendiente")
    rows = csv_content.splitlines()

    assert len(rows) == 102
    assert rows[0] == "pedido_id,num_pedido,cliente_id,empleado_id,fecha,importe,estado"
    assert rows[1] == "1,1,8,,2026-12-16,12.50,pendiente"
    assert rows[-1] == "101,101,8,2,2026-12-16,8.00,confirmado"
    assert [call["offset"] for call in calls] == [0, 100]
    assert all(call["cliente_id"] == 8 for call in calls)


def test_export_payments_returns_headers_when_empty(monkeypatch):
    monkeypatch.setattr(
        export_repo,
        "ver_pagos",
        lambda **kwargs: {"total": 0, "datos": []},
    )

    content = export_repo.exportar_pagos(metodo_pago="tarjeta")

    assert content == "pago_id,pedido_id,cliente_id,importe,metodo_pago,fecha_pago\r\n"


def test_export_cash_close_writes_single_summary(monkeypatch):
    summary = {
        "fecha": "2026-12-16",
        "total_ingresos": "32.50",
        "total_efectivo": "10.00",
        "total_tarjeta": "22.50",
        "total_pagos": 3,
        "pagos_efectivo": 1,
        "pagos_tarjeta": 2,
    }
    monkeypatch.setattr(export_repo, "cierre_caja", lambda fecha: summary)

    content = export_repo.exportar_cierre_caja("2026-12-16")

    lines = content.splitlines()
    assert lines[0] == (
        "fecha,total_ingresos,total_efectivo,total_tarjeta,total_pagos,pagos_efectivo,pagos_tarjeta"
    )
    assert lines[1] == "2026-12-16,32.50,10.00,22.50,3,1,2"


def test_export_propagates_repository_error(monkeypatch):
    def fail(**kwargs):
        raise DatabaseError("fallo de consulta")

    monkeypatch.setattr(export_repo, "ver_pagos", fail)

    with pytest.raises(DatabaseError, match="fallo de consulta"):
        export_repo.exportar_pagos()
