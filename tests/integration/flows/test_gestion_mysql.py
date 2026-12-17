"""Altas, cambios y bajas de clientes, empleados, platos y menús, con sus restricciones."""

import pytest
from tests.integration.flows.conftest import CLAVE, alta_cliente
from tests.integration.flows.helpers import crear_pedido, importe, pagar

pytestmark = pytest.mark.integration


def persona(email, **extra):
    return {"nombre": "Nora", "apellido": "Prueba", "email": email, "password": CLAVE} | extra


def test_customer_lifecycle(client, admin, cliente):
    cliente_id, sesion = cliente
    ruta = f"/clientes/{cliente_id}"

    assert client.post("/clientes", json=persona("ana@example.com")).status_code == 409
    # El correo es único entre todos los usuarios, también frente al personal.
    assert client.post("/clientes", json=persona("admin@example.com")).status_code == 409

    cambio = client.patch(ruta, headers=sesion, json={"telefono": "600000000"})
    assert cambio.status_code == 200
    assert client.get(ruta, headers=admin).json()["telefono"] == "600000000"
    assert client.get("/clientes", headers=admin).json()["total"] == 1

    assert client.delete(ruta, headers=admin).status_code == 200
    assert client.get(ruta, headers=admin).status_code == 404
    assert client.get(ruta, headers=sesion).status_code == 401
    login = client.post("/auth/login", data={"username": "ana@example.com", "password": CLAVE})
    assert login.status_code == 401


def test_employee_lifecycle(client, admin, empleado):
    empleado_id, _ = empleado
    ruta = f"/empleados/{empleado_id}"

    repetido = client.post("/empleados", headers=admin, json=persona("eva@example.com"))
    assert repetido.status_code == 409

    alta_cliente(client, "ana@example.com")
    ocupado = client.patch(ruta, headers=admin, json={"email": "ana@example.com"})
    assert ocupado.status_code == 409

    assert client.patch(ruta, headers=admin, json={"nombre": "Elena"}).status_code == 200
    assert client.get(ruta, headers=admin).json()["nombre"] == "Elena"

    assert client.delete(ruta, headers=admin).status_code == 200
    assert client.get(ruta, headers=admin).status_code == 404


def test_people_with_orders_and_last_admin_cannot_be_deleted(client, admin, cliente, empleado):
    cliente_id, sesion_cliente = cliente
    empleado_id, sesion_empleado = empleado
    pedido_id = crear_pedido(client, sesion_cliente, (1, 1))["pedido_id"]
    assert pagar(client, sesion_cliente, pedido_id).status_code == 201
    asignacion = client.patch(f"/pedidos/{pedido_id}/asignacion", headers=sesion_empleado)
    assert asignacion.status_code == 200

    assert client.delete(f"/clientes/{cliente_id}", headers=admin).status_code == 409
    assert client.delete(f"/empleados/{empleado_id}", headers=admin).status_code == 409

    admin_id = client.get("/auth/me", headers=admin).json()["empleado_id"]
    assert client.delete(f"/empleados/{admin_id}", headers=admin).status_code == 409


def test_dish_and_menu_lifecycle(client, admin):
    plato = client.post(
        "/platos",
        headers=admin,
        json={"nombre_plato": "Sopa", "tipo": "entrante", "precio": "4.25"},
    )
    assert plato.status_code == 201
    plato_id = plato.json()["plato_id"]
    composicion = {"entrante": plato_id, "principal": 5, "postre": 9, "bebida": 13}
    datos = {"nombre_menu": "Sopa y más", "menu_precio": "11.00", "menu_activo": 1}

    mal_categoria = datos | composicion | {"entrante": 5}
    assert client.post("/menus", headers=admin, json=mal_categoria).status_code == 400
    inexistente = datos | composicion | {"entrante": 999}
    assert client.post("/menus", headers=admin, json=inexistente).status_code == 404

    menu = client.post("/menus", headers=admin, json=datos | composicion)
    assert menu.status_code == 201
    ruta_menu = f"/menus/{menu.json()['menu_id']}"
    assert client.get(ruta_menu).status_code == 200

    ruta_plato = f"/platos/{plato_id}"
    assert client.patch(ruta_plato, headers=admin, json={"tipo": "postre"}).status_code == 409
    assert client.delete(ruta_plato, headers=admin).status_code == 409

    # Un plato agotado retira de la venta los menús que lo incluyen.
    assert client.patch(ruta_plato, headers=admin, json={"disponible": 0}).status_code == 200
    assert client.get(ruta_menu).status_code == 404
    assert client.patch(ruta_menu, headers=admin, json={"menu_activo": 1}).status_code == 409

    cambio = client.patch(ruta_menu, headers=admin, json={"entrante": 1, "nombre_menu": "Sin sopa"})
    assert cambio.status_code == 200
    assert client.get(ruta_menu, headers=admin).json()["entrante"]["plato_id"] == 1

    assert client.delete(ruta_plato, headers=admin).status_code == 200
    assert client.get(ruta_plato, headers=admin).status_code == 404


def test_ordered_menu_can_be_retired_but_not_recomposed(client, admin, cliente):
    _, sesion_cliente = cliente
    crear_pedido(client, sesion_cliente, (1, 1))

    assert client.patch("/menus/1", headers=admin, json={"entrante": 1}).status_code == 409
    assert client.patch("/menus/1", headers=admin, json={"menu_precio": "13.00"}).status_code == 200

    assert client.delete("/menus/1", headers=admin).status_code == 200
    assert client.get("/menus/1").status_code == 404
    assert importe(client.get("/menus/1", headers=admin).json()["menu_precio"]) == importe("13")
    nuevo = client.post(
        "/pedidos", headers=sesion_cliente, json={"menus": [{"menu_id": 1, "cantidad": 1}]}
    )
    assert nuevo.status_code == 409
