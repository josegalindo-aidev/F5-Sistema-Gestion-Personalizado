"""Proceso completo de un pedido: crear, pagar, reclamar y finalizar."""

import pytest
from tests.integration.flows.conftest import alta_cliente
from tests.integration.flows.helpers import crear_pedido, importe, pagar

pytestmark = pytest.mark.integration


def test_order_goes_from_creation_to_completion(client, cliente, empleado):
    cliente_id, sesion_cliente = cliente
    empleado_id, sesion_empleado = empleado

    pedido = crear_pedido(client, sesion_cliente, (1, 2), (2, 1))
    ruta = f"/pedidos/{pedido['pedido_id']}"
    assert importe(pedido["importe"]) == importe("38.50")
    assert (pedido["estado"], pedido["cliente_id"], pedido["num_pedido"]) == (
        "pendiente",
        cliente_id,
        1,
    )

    # Sin pago no se puede reclamar.
    assert client.patch(f"{ruta}/asignacion", headers=sesion_empleado).status_code == 409

    pago = pagar(client, sesion_cliente, pedido["pedido_id"])
    assert pago.status_code == 201
    assert importe(pago.json()["importe"]) == importe("38.50")
    assert client.get(ruta, headers=sesion_cliente).json()["estado"] == "confirmado"

    reclamado = client.patch(f"{ruta}/asignacion", headers=sesion_empleado)
    assert reclamado.status_code == 200
    assert reclamado.json()["empleado_id"] == empleado_id

    final = client.patch(f"{ruta}/estado", headers=sesion_empleado, json={"estado": "finalizado"})
    assert final.status_code == 200

    guardado = client.get(ruta, headers=sesion_cliente).json()
    assert (guardado["estado"], guardado["empleado_id"]) == ("finalizado", empleado_id)
    assert sorted((d["menu_id"], d["cantidad"]) for d in guardado["detalles"]) == [(1, 2), (2, 1)]
    assert client.get(f"{ruta}/pago", headers=sesion_cliente).json()["metodo_pago"] == "tarjeta"


def test_order_rules_are_enforced_at_every_step(client, admin, cliente, empleado):
    _, sesion_cliente = cliente
    _, sesion_empleado = empleado
    _, sesion_ajena = alta_cliente(client, "otro@example.com")
    pedido_id = crear_pedido(client, sesion_cliente, (1, 1))["pedido_id"]
    ruta = f"/pedidos/{pedido_id}"
    finalizar = {"estado": "finalizado"}

    assert client.get(ruta, headers=sesion_ajena).status_code == 403
    assert pagar(client, sesion_ajena, pedido_id).status_code == 403
    assert client.delete(ruta, headers=sesion_ajena).status_code == 403

    assert pagar(client, sesion_cliente, pedido_id).status_code == 201
    assert pagar(client, sesion_cliente, pedido_id).status_code == 409
    assert client.delete(ruta, headers=sesion_cliente).status_code == 409

    sin_asignar = client.patch(f"{ruta}/estado", headers=sesion_empleado, json=finalizar)
    assert sin_asignar.status_code == 409

    assert client.patch(f"{ruta}/asignacion", headers=sesion_empleado).status_code == 200
    assert client.patch(f"{ruta}/asignacion", headers=admin).status_code == 409
    assert client.patch(f"{ruta}/estado", headers=admin, json=finalizar).status_code == 409


def test_pending_order_can_be_cancelled_and_listings_are_private(client, cliente):
    _, sesion_cliente = cliente
    _, sesion_ajena = alta_cliente(client, "otro@example.com")
    primero = crear_pedido(client, sesion_cliente, (1, 1))
    segundo = crear_pedido(client, sesion_cliente, (2, 1))
    assert segundo["num_pedido"] == primero["num_pedido"] + 1

    assert client.get("/pedidos", headers=sesion_ajena).json()["total"] == 0

    ruta = f"/pedidos/{primero['pedido_id']}"
    assert client.delete(ruta, headers=sesion_cliente).status_code == 200
    assert client.get(ruta, headers=sesion_cliente).status_code == 404
    assert client.get("/pedidos", headers=sesion_cliente).json()["total"] == 1


def test_order_keeps_its_price_after_the_menu_changes(client, admin, cliente):
    _, sesion_cliente = cliente
    pedido = crear_pedido(client, sesion_cliente, (1, 1))

    cambio = client.patch("/menus/1", headers=admin, json={"menu_precio": "20.00"})
    assert cambio.status_code == 200

    guardado = client.get(f"/pedidos/{pedido['pedido_id']}", headers=sesion_cliente).json()
    assert importe(guardado["importe"]) == importe("12.50")
    assert importe(guardado["detalles"][0]["precio_unitario"]) == importe("12.50")
