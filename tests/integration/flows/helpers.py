"""Pasos comunes de los procesos de pedido."""

from decimal import Decimal


def importe(valor):
    return Decimal(str(valor))


def crear_pedido(client, sesion, *lineas):
    menus = [{"menu_id": menu_id, "cantidad": cantidad} for menu_id, cantidad in lineas]
    respuesta = client.post("/pedidos", headers=sesion, json={"menus": menus})
    assert respuesta.status_code == 201, respuesta.text

    return respuesta.json()


def pagar(client, sesion, pedido_id, metodo="tarjeta"):
    return client.post(f"/pedidos/{pedido_id}/pago", headers=sesion, json={"metodo_pago": metodo})
