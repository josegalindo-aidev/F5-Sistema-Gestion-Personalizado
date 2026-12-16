"""Validación temprana en operaciones críticas y CRUD."""

import pytest

import restaurante.repositories.clientes as clientes_repo
import restaurante.repositories.empleados as empleados_repo
import restaurante.repositories.menus as menus_repo
import restaurante.repositories.pagos as pagos_repo
import restaurante.repositories.pedidos as pedidos_repo
from restaurante.core.exceptions import ValidationError

pytestmark = pytest.mark.unit


def fail_if_db_is_used(*args, **kwargs):
    pytest.fail("Una entrada inválida no debe abrir una conexión a MySQL.")


def test_menu_list_rejects_bad_pagination_before_connecting(monkeypatch):
    monkeypatch.setattr(menus_repo, "get_connection", fail_if_db_is_used)
    with pytest.raises(ValidationError):
        menus_repo.ver_menus(limit=0)
    with pytest.raises(ValidationError):
        menus_repo.ver_menus(offset=-1)


def test_menu_detail_rejects_invalid_id_before_connecting(monkeypatch):
    monkeypatch.setattr(menus_repo, "get_connection", fail_if_db_is_used)
    with pytest.raises(ValidationError):
        menus_repo.ver_menu(True)


@pytest.mark.parametrize(
    "selection",
    [
        [],
        {},
        [{"menu_id": 1}],
        [{"menu_id": 1, "cantidad": 0}],
        [{"menu_id": 1, "cantidad": 1, "precio": 5}],
    ],
)
def test_order_creation_rejects_invalid_menu_selection(monkeypatch, selection):
    monkeypatch.setattr(pedidos_repo, "get_connection", fail_if_db_is_used)
    with pytest.raises(ValidationError):
        pedidos_repo.crear_pedido(1, selection)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"metodo_pago": "bitcoin"},
        {"fecha_desde": "2026-02-01", "fecha_hasta": "2026-01-01"},
        {"limit": 0},
    ],
)
def test_payment_query_rejects_invalid_filters(monkeypatch, kwargs):
    monkeypatch.setattr(pagos_repo, "get_connection", fail_if_db_is_used)
    with pytest.raises(ValidationError):
        pagos_repo.ver_pagos(**kwargs)


@pytest.mark.parametrize("payment_method", ["", "bitcoin", None])
def test_payment_creation_rejects_invalid_method(monkeypatch, payment_method):
    monkeypatch.setattr(pagos_repo, "get_connection", fail_if_db_is_used)
    with pytest.raises(ValidationError):
        pagos_repo.registrar_pago(1, payment_method)


@pytest.mark.parametrize(
    ("repository", "function", "args"),
    [
        (clientes_repo, "ver_cliente", (0,)),
        (clientes_repo, "actualizar_cliente", (1,)),
        (empleados_repo, "ver_empleado", (-1,)),
        (empleados_repo, "actualizar_empleado", (1,)),
    ],
)
def test_customer_and_employee_crud_reject_invalid_operations(
    monkeypatch, repository, function, args
):
    monkeypatch.setattr(repository, "get_connection", fail_if_db_is_used)
    with pytest.raises(ValidationError):
        getattr(repository, function)(*args)
