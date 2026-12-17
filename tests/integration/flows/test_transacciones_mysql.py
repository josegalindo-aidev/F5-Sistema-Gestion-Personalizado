"""Un fallo a mitad de una operación no deja datos a medias.

El fallo lo provoca la propia MySQL mediante un disparador en el paso
intermedio, de modo que el `rollback` que se comprueba es el real.
"""

from contextlib import contextmanager

import pytest
from tests.integration.flows.conftest import CLAVE, consultar, ejecutar_sql
from tests.integration.flows.helpers import crear_pedido, pagar

pytestmark = pytest.mark.integration


@contextmanager
def fallo_en(operacion, tabla, condicion="TRUE"):
    """Hace fallar en MySQL una escritura concreta mientras dure el bloque."""

    ejecutar_sql(
        "DROP TRIGGER IF EXISTS fallo_de_prueba",
        f"CREATE TRIGGER fallo_de_prueba BEFORE {operacion} ON {tabla} FOR EACH ROW "
        f"BEGIN IF {condicion} THEN "
        "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'fallo de prueba'; "
        "END IF; END",
    )

    try:
        yield
    finally:
        ejecutar_sql("DROP TRIGGER IF EXISTS fallo_de_prueba")


def total(tabla):
    return consultar(f"SELECT COUNT(*) FROM {tabla}")[0][0]


def assert_error_interno(respuesta):
    assert respuesta.status_code == 500
    assert respuesta.json()["detail"] == "Error interno de base de datos."


def test_order_is_not_half_created(client, cliente):
    _, sesion = cliente
    lineas = {"menus": [{"menu_id": 1, "cantidad": 1}, {"menu_id": 2, "cantidad": 1}]}

    # Falla en la segunda línea: la cabecera y la primera ya están insertadas.
    with fallo_en("INSERT", "pedido_menu", "NEW.menu_id = 2"):
        assert_error_interno(client.post("/pedidos", headers=sesion, json=lineas))

    assert (total("pedidos"), total("pedido_menu")) == (0, 0)
    # El bloqueo se liberó y la numeración no ha saltado.
    assert crear_pedido(client, sesion, (1, 1))["num_pedido"] == 1


def test_payment_is_not_recorded_if_the_order_cannot_be_confirmed(client, cliente):
    _, sesion = cliente
    pedido_id = crear_pedido(client, sesion, (1, 1))["pedido_id"]

    with fallo_en("UPDATE", "pedidos"):
        assert_error_interno(pagar(client, sesion, pedido_id))

    assert total("pagos") == 0
    assert consultar("SELECT estado FROM pedidos") == [("pendiente",)]
    assert pagar(client, sesion, pedido_id).status_code == 201


def test_cancellation_keeps_the_lines_if_the_order_cannot_be_deleted(client, cliente):
    _, sesion = cliente
    pedido_id = crear_pedido(client, sesion, (1, 1), (2, 1))["pedido_id"]

    with fallo_en("DELETE", "pedidos"):
        assert_error_interno(client.delete(f"/pedidos/{pedido_id}", headers=sesion))

    assert (total("pedidos"), total("pedido_menu")) == (1, 2)


def test_customer_is_not_registered_without_account(client):
    datos = {"nombre": "Ana", "apellido": "Cliente", "email": "a@example.com", "password": CLAVE}

    with fallo_en("INSERT", "usuarios"):
        assert_error_interno(client.post("/clientes", json=datos))

    assert (total("clientes"), total("usuarios")) == (0, 0)


def test_employee_is_not_registered_without_account(client, admin):
    datos = {"nombre": "Eva", "apellido": "Sala", "email": "e@example.com", "password": CLAVE}
    antes = (total("empleados"), total("usuarios"))

    with fallo_en("INSERT", "usuarios"):
        assert_error_interno(client.post("/empleados", headers=admin, json=datos))

    assert (total("empleados"), total("usuarios")) == antes


@pytest.mark.parametrize(("persona", "tabla"), [("cliente", "clientes"), ("empleado", "empleados")])
def test_account_is_kept_if_the_profile_cannot_be_deleted(client, admin, request, persona, tabla):
    persona_id, sesion = request.getfixturevalue(persona)
    antes = (total(tabla), total("usuarios"))

    # La cuenta se borra antes que el perfil: debe recuperarse.
    with fallo_en("DELETE", tabla):
        assert_error_interno(client.delete(f"/{tabla}/{persona_id}", headers=admin))

    assert (total(tabla), total("usuarios")) == antes
    assert client.get("/auth/me", headers=sesion).status_code == 200


def test_dish_stays_available_if_its_menus_cannot_be_withdrawn(client, admin):
    with fallo_en("UPDATE", "menus"):
        assert_error_interno(client.patch("/platos/2", headers=admin, json={"disponible": 0}))

    assert consultar("SELECT disponible FROM platos WHERE plato_id = 2") == [(1,)]
    assert consultar("SELECT menu_activo FROM menus WHERE menu_id = 1") == [(1,)]
