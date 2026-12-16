"""Cierre de caja y exportaciones sobre pedidos y pagos conocidos."""

import csv
from io import StringIO

import pytest
from tests.integration.flows.conftest import ejecutar_sql
from tests.integration.flows.helpers import crear_pedido, importe, pagar

pytestmark = pytest.mark.integration


@pytest.fixture
def ventas(client, cliente):
    """Tres pedidos: uno pagado con tarjeta, otro en efectivo y otro sin pagar."""

    _, sesion = cliente
    pedidos = [crear_pedido(client, sesion, (menu_id, 1))["pedido_id"] for menu_id in (1, 2, 3)]
    assert pagar(client, sesion, pedidos[0], "tarjeta").status_code == 201
    assert pagar(client, sesion, pedidos[1], "efectivo").status_code == 201

    return pedidos


def filas_csv(client, sesion, recurso):
    respuesta = client.get(f"/exportaciones/{recurso}", headers=sesion)
    assert respuesta.status_code == 200

    return list(csv.DictReader(StringIO(respuesta.text)))


def cierre(client, sesion, **parametros):
    respuesta = client.get("/caja/cierre", headers=sesion, params=parametros)
    assert respuesta.status_code == 200

    return respuesta.json()


def assert_cierre(resumen, total, efectivo, tarjeta, numero):
    assert importe(resumen["total_ingresos"]) == importe(total)
    assert importe(resumen["total_efectivo"]) == importe(efectivo)
    assert importe(resumen["total_tarjeta"]) == importe(tarjeta)
    assert int(resumen["total_pagos"]) == numero


def test_cash_closing_adds_only_the_payments_of_the_day(client, admin, ventas):
    assert_cierre(cierre(client, admin), "26.00", "13.50", "12.50", 2)

    ejecutar_sql(
        f"UPDATE pagos SET fecha_pago = '2026-01-15 12:00:00' WHERE pedido_id = {ventas[1]}"
    )

    assert_cierre(cierre(client, admin), "12.50", "0", "12.50", 1)
    assert_cierre(cierre(client, admin, fecha="2026-01-15"), "13.50", "13.50", "0", 1)
    assert_cierre(cierre(client, admin, fecha="2026-01-16"), "0", "0", "0", 0)


def test_payment_listing_filters_by_method_and_date(client, admin, ventas):
    efectivo = client.get("/pagos", headers=admin, params={"metodo_pago": "efectivo"}).json()
    assert [pago["pedido_id"] for pago in efectivo["datos"]] == [ventas[1]]

    antiguos = client.get("/pagos", headers=admin, params={"fecha_hasta": "2026-01-01"}).json()
    assert antiguos["total"] == 0


def test_exports_match_the_stored_data(client, admin, ventas):
    pedidos = filas_csv(client, admin, "pedidos")
    assert sorted(int(f["pedido_id"]) for f in pedidos) == ventas
    assert sorted(f["estado"] for f in pedidos) == ["confirmado", "confirmado", "pendiente"]

    pagos = filas_csv(client, admin, "pagos")
    assert sorted((f["metodo_pago"], importe(f["importe"])) for f in pagos) == [
        ("efectivo", importe("13.50")),
        ("tarjeta", importe("12.50")),
    ]

    (caja,) = filas_csv(client, admin, "caja")
    assert_cierre(caja, "26.00", "13.50", "12.50", 2)


def test_exports_are_reserved_for_administrators(client, cliente, empleado, ventas):
    for _, sesion in (cliente, empleado):
        assert client.get("/exportaciones/pagos", headers=sesion).status_code == 403
        assert client.get("/caja/cierre", headers=sesion).status_code == 403
