"""Peticiones simultáneas contra MySQL: los bloqueos deben impedir duplicados.

Para que la coincidencia no dependa del azar, una conexión externa retiene el
mismo bloqueo que necesita la aplicación y solo lo libera cuando las dos
peticiones están esperándolo.
"""

import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from tests.integration.flows.conftest import alta_cliente, conectar, consultar
from tests.integration.flows.helpers import crear_pedido, pagar

from restaurante.database.connection import POOL_SIZE

pytestmark = pytest.mark.integration

ESPERAN_FILA = "SELECT COUNT(DISTINCT REQUESTING_THREAD_ID) FROM performance_schema.data_lock_waits"
ESPERAN_BLOQUEO_NOMBRADO = (
    "SELECT COUNT(*) FROM information_schema.processlist WHERE STATE = 'User lock'"
)


def coincidir(sentencia_bloqueo, consulta_esperas, *peticiones):
    """Lanza las peticiones a la vez mientras otra conexión retiene el bloqueo."""

    conexion = conectar()

    try:
        cursor = conexion.cursor()
        conexion.start_transaction()
        cursor.execute(sentencia_bloqueo)
        cursor.fetchall()

        with ThreadPoolExecutor(max_workers=len(peticiones)) as hilos:
            futuros = [hilos.submit(peticion) for peticion in peticiones]

            try:
                limite = time.monotonic() + 8

                while consultar(consulta_esperas)[0][0] < len(peticiones):
                    assert time.monotonic() < limite, "Las peticiones no esperan el bloqueo."
                    time.sleep(0.05)
            finally:
                # Liberar siempre: si no, las peticiones no terminarían.
                conexion.rollback()
                cursor.execute("SELECT RELEASE_ALL_LOCKS()")
                cursor.fetchall()

            return [futuro.result(timeout=30) for futuro in futuros]
    finally:
        conexion.close()


def bloqueo_de_pedido(pedido_id):
    return f"SELECT pedido_id FROM pedidos WHERE pedido_id = {pedido_id} FOR UPDATE"


def codigos(respuestas):
    return sorted(respuesta.status_code for respuesta in respuestas)


def test_two_simultaneous_payments_charge_the_order_once(client, cliente):
    _, sesion = cliente
    pedido_id = crear_pedido(client, sesion, (1, 1))["pedido_id"]

    respuestas = coincidir(
        bloqueo_de_pedido(pedido_id),
        ESPERAN_FILA,
        lambda: pagar(client, sesion, pedido_id, "tarjeta"),
        lambda: pagar(client, sesion, pedido_id, "efectivo"),
    )

    assert codigos(respuestas) == [201, 409]
    assert consultar("SELECT COUNT(*) FROM pagos") == [(1,)]
    assert consultar("SELECT estado FROM pedidos") == [("confirmado",)]


def test_two_employees_cannot_claim_the_same_order(client, admin, cliente, empleado):
    _, sesion_cliente = cliente
    _, sesion_empleado = empleado
    pedido_id = crear_pedido(client, sesion_cliente, (1, 1))["pedido_id"]
    assert pagar(client, sesion_cliente, pedido_id).status_code == 201
    ruta = f"/pedidos/{pedido_id}/asignacion"

    respuestas = coincidir(
        bloqueo_de_pedido(pedido_id),
        ESPERAN_FILA,
        lambda: client.patch(ruta, headers=sesion_empleado),
        lambda: client.patch(ruta, headers=admin),
    )

    assert codigos(respuestas) == [200, 409]
    ganador = next(r for r in respuestas if r.status_code == 200).json()["empleado_id"]
    assert consultar("SELECT empleado_id FROM pedidos") == [(ganador,)]


def test_simultaneous_orders_get_consecutive_numbers(client, cliente):
    _, sesion = cliente
    _, otra_sesion = alta_cliente(client, "otro@example.com")
    menus = {"menus": [{"menu_id": 1, "cantidad": 1}]}

    respuestas = coincidir(
        "SELECT GET_LOCK('restaurante.crear_pedido', 0)",
        ESPERAN_BLOQUEO_NOMBRADO,
        lambda: client.post("/pedidos", headers=sesion, json=menus),
        lambda: client.post("/pedidos", headers=otra_sesion, json=menus),
        lambda: client.post("/pedidos", headers=sesion, json=menus),
    )

    assert codigos(respuestas) == [201, 201, 201]
    assert sorted(r.json()["num_pedido"] for r in respuestas) == [1, 2, 3]
    assert consultar("SELECT COUNT(*) FROM pedido_menu") == [(3,)]


def test_requests_beyond_the_pool_size_wait_for_a_connection(client):
    esperan_tabla = (
        "SELECT COUNT(*) FROM information_schema.processlist "
        "WHERE STATE = 'Waiting for table metadata lock'"
    )
    simultaneas = POOL_SIZE + 3
    conexion = conectar()

    try:
        cursor = conexion.cursor()
        cursor.execute("LOCK TABLES menus WRITE, platos WRITE")

        with ThreadPoolExecutor(max_workers=simultaneas) as hilos:
            futuros = [hilos.submit(client.get, "/menus") for _ in range(simultaneas)]

            try:
                limite = time.monotonic() + 8

                # Todas las conexiones del pool quedan ocupadas.
                while consultar(esperan_tabla)[0][0] < POOL_SIZE:
                    assert time.monotonic() < limite, "El pool no se ha llenado."
                    time.sleep(0.05)

                # Las peticiones sobrantes deben seguir esperando, no fallar.
                time.sleep(1)
                terminadas = sum(futuro.done() for futuro in futuros)
            finally:
                cursor.execute("UNLOCK TABLES")

            respuestas = [futuro.result(timeout=30) for futuro in futuros]
    finally:
        conexion.close()

    assert terminadas == 0
    assert codigos(respuestas) == [200] * simultaneas
