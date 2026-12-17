"""Cada aviso en tiempo real llega solo a quien corresponde."""

from contextlib import contextmanager

import pytest
from tests.integration.flows.conftest import alta_cliente
from tests.integration.flows.helpers import crear_pedido, pagar

from restaurante.infrastructure.realtime.manager import manager

pytestmark = pytest.mark.integration

ORIGEN = "http://127.0.0.1:8000"
FIN = {"tipo": "fin"}


@contextmanager
def conectado(client, sesion):
    token = sesion["Authorization"].removeprefix("Bearer ")

    with client.websocket_connect("/ws", headers={"origin": ORIGEN}) as canal:
        canal.send_text(token)
        assert canal.receive_json()["tipo"] == "conexion_exitosa"

        yield canal


def marcar(client, *clientes_id):
    """Encola una marca tras los avisos pendientes, para poder leer sin bloquearse."""

    # La marca al personal llega a todas sus conexiones: se envía una sola vez.
    client.portal.call(manager.broadcast_personal, FIN)

    for cliente_id in clientes_id:
        client.portal.call(manager.send_cliente, cliente_id, FIN)


def recibidos(canal):
    """Los avisos ya están en cola cuando responde la petición: van antes de la marca."""

    avisos = []

    while (mensaje := canal.receive_json()) != FIN:
        avisos.append(mensaje)

    return avisos


def aviso(tipo, pedido_id, **extra):
    return {"tipo": tipo, "pedido_id": pedido_id, **extra}


def test_each_step_notifies_only_its_recipients(client, admin, empleado, cliente):
    propietario_id, propietario = cliente
    otro_id, otro = alta_cliente(client, "luis@example.com")
    _, sala = empleado

    with (
        conectado(client, sala) as canal_sala,
        conectado(client, admin) as canal_admin,
        conectado(client, propietario) as canal_propietario,
        conectado(client, otro) as canal_otro,
    ):

        def comprobar(personal, para_propietario):
            marcar(client, propietario_id, otro_id)
            assert recibidos(canal_sala) == personal
            assert recibidos(canal_admin) == personal
            assert recibidos(canal_propietario) == para_propietario
            assert recibidos(canal_otro) == []

        pedido_id = crear_pedido(client, propietario, (1, 1))["pedido_id"]
        comprobar([], [])

        assert pagar(client, propietario, pedido_id).status_code == 201
        comprobar([aviso("pedido_pagado", pedido_id)], [])

        respuesta = client.patch(f"/pedidos/{pedido_id}/asignacion", headers=sala)
        assert respuesta.status_code == 200, respuesta.text
        comprobar([], [aviso("pedido_confirmado", pedido_id, estado="confirmado")])

        respuesta = client.patch(
            f"/pedidos/{pedido_id}/estado", headers=sala, json={"estado": "finalizado"}
        )
        assert respuesta.status_code == 200, respuesta.text
        comprobar([], [aviso("pedido_finalizado", pedido_id, estado="finalizado")])


def test_rejected_payment_notifies_nobody(client, empleado, cliente):
    propietario_id, propietario = cliente
    _, sala = empleado
    pedido_id = crear_pedido(client, propietario, (1, 1))["pedido_id"]
    assert pagar(client, propietario, pedido_id).status_code == 201

    with (
        conectado(client, sala) as canal_sala,
        conectado(client, propietario) as canal_propietario,
    ):
        assert pagar(client, propietario, pedido_id).status_code == 409

        marcar(client, propietario_id)
        assert recibidos(canal_sala) == []
        assert recibidos(canal_propietario) == []
