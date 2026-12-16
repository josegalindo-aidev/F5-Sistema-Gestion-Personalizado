"""Validaciones de entrada: cada dato no válido se rechaza antes de conectar con MySQL."""

import pytest

import restaurante.repositories.caja as caja_repo
import restaurante.repositories.clientes as clientes_repo
import restaurante.repositories.empleados as empleados_repo
import restaurante.repositories.menus as menus_repo
import restaurante.repositories.pagos as pagos_repo
import restaurante.repositories.platos as platos_repo
import restaurante.repositories.usuarios as usuarios_repo
from restaurante.core.exceptions import ValidationError

pytestmark = pytest.mark.unit

LARGO = "x" * 101
PERSONA = {
    "nombre": "Ana",
    "apellido": "Ejemplo",
    "email": "ana@example.com",
    "password": "clave-de-prueba-larga",
}
PLATO = {"nombre_plato": "Flan", "tipo": "postre", "precio": "3.50"}
MENU = {
    "nombre_menu": "Diario",
    "entrante": 1,
    "principal": 2,
    "postre": 3,
    "bebida": 4,
    "menu_precio": "15.50",
}

NOMBRES_MALOS = [1, "   ", LARGO]
EMAILS_MALOS = [1, "sin-arroba", f"{'x' * 250}@example.com"]
PRECIOS_MALOS = ["abc", "-1", "NaN", "100000000", "1.005"]
BANDERAS_MALAS = [2, "1"]
IDS_MALOS = [0, "1"]
PAGINACION = {"limit": [0, 101, "10"], "offset": [-1, "0"]}


def casos(funcion, base, invalidos):
    """Genera un caso por cada valor no válido, partiendo de argumentos correctos."""

    return [
        pytest.param(funcion, base | {campo: valor}, id=f"{funcion.__name__}-{campo}-{indice}")
        for campo, valores in invalidos.items()
        for indice, valor in enumerate(valores)
    ]


DATOS_PERSONA = {
    "nombre": NOMBRES_MALOS,
    "apellido": NOMBRES_MALOS,
    "email": EMAILS_MALOS,
    "password": [1, " " * 20, "corta", "x" * 129],
    "telefono": [1, "6" * 21],
}
CAMBIOS_PERSONA = {
    "nombre": NOMBRES_MALOS,
    "apellido": NOMBRES_MALOS,
    "email": EMAILS_MALOS,
    "telefono": [1, "6" * 21],
}
DATOS_MENU = {
    "nombre_menu": NOMBRES_MALOS,
    "entrante": IDS_MALOS,
    "principal": IDS_MALOS,
    "postre": IDS_MALOS,
    "bebida": IDS_MALOS,
    "menu_precio": [*PRECIOS_MALOS, "0"],
    "menu_activo": BANDERAS_MALAS,
}

CASOS = [
    *casos(clientes_repo.ver_clientes, {}, {"nombre": NOMBRES_MALOS, **PAGINACION}),
    *casos(clientes_repo.ver_cliente, {}, {"cliente_id": IDS_MALOS}),
    *casos(clientes_repo.registrar_cliente, PERSONA, DATOS_PERSONA),
    *casos(clientes_repo.actualizar_cliente, {"cliente_id": 7}, CAMBIOS_PERSONA),
    *casos(clientes_repo.actualizar_cliente, {"nombre": "Ana"}, {"cliente_id": IDS_MALOS}),
    *casos(clientes_repo.actualizar_cliente, {}, {"cliente_id": [7]}),
    *casos(clientes_repo.eliminar_cliente, {}, {"cliente_id": IDS_MALOS}),
    *casos(
        empleados_repo.ver_empleados,
        {},
        {"nombre": NOMBRES_MALOS, "rol": ["cliente"], **PAGINACION},
    ),
    *casos(empleados_repo.ver_empleado, {}, {"empleado_id": IDS_MALOS}),
    *casos(
        empleados_repo.registrar_empleado, PERSONA, DATOS_PERSONA | {"rol": ["cliente", "root"]}
    ),
    *casos(empleados_repo.actualizar_empleado, {"empleado_id": 4}, CAMBIOS_PERSONA),
    *casos(empleados_repo.actualizar_empleado, {"nombre": "Ana"}, {"empleado_id": IDS_MALOS}),
    *casos(empleados_repo.actualizar_empleado, {}, {"empleado_id": [4]}),
    *casos(empleados_repo.eliminar_empleado, {}, {"empleado_id": IDS_MALOS}),
    *casos(
        platos_repo.ver_platos,
        {},
        {"tipo": ["sopa"], "disponible": BANDERAS_MALAS, **PAGINACION},
    ),
    *casos(platos_repo.ver_plato, {}, {"plato_id": IDS_MALOS}),
    *casos(
        platos_repo.crear_plato,
        PLATO,
        {
            "nombre_plato": NOMBRES_MALOS,
            "tipo": ["sopa"],
            "precio": PRECIOS_MALOS,
            "disponible": BANDERAS_MALAS,
        },
    ),
    *casos(
        platos_repo.actualizar_plato,
        {"plato_id": 5},
        {
            "nombre_plato": NOMBRES_MALOS,
            "tipo": ["sopa"],
            "precio": PRECIOS_MALOS,
            "disponible": BANDERAS_MALAS,
        },
    ),
    *casos(platos_repo.actualizar_plato, {"disponible": 1}, {"plato_id": IDS_MALOS}),
    *casos(platos_repo.actualizar_plato, {}, {"plato_id": [5]}),
    *casos(platos_repo.eliminar_plato, {}, {"plato_id": IDS_MALOS}),
    *casos(menus_repo.ver_menus, {}, {"menu_activo": BANDERAS_MALAS, **PAGINACION}),
    *casos(menus_repo.ver_menu, {}, {"menu_id": IDS_MALOS}),
    *casos(menus_repo.crear_menu, MENU, DATOS_MENU),
    *casos(menus_repo.actualizar_menu, {"menu_id": 9}, DATOS_MENU),
    *casos(menus_repo.actualizar_menu, {"menu_activo": 1}, {"menu_id": IDS_MALOS}),
    *casos(menus_repo.actualizar_menu, {}, {"menu_id": [9]}),
    *casos(menus_repo.eliminar_menu, {}, {"menu_id": IDS_MALOS}),
    *casos(
        pagos_repo.ver_pagos,
        {},
        {
            "pedido_id": IDS_MALOS,
            "cliente_id": IDS_MALOS,
            "metodo_pago": ["bizum"],
            "fecha_desde": [1, "16/12/2026", "20261216"],
            "fecha_hasta": [1, "2026-13-01"],
            **PAGINACION,
        },
    ),
    *casos(
        pagos_repo.ver_pagos,
        {"fecha_hasta": "2026-12-01"},
        {"fecha_desde": ["2026-12-16"]},
    ),
    *casos(pagos_repo.ver_pago, {}, {"pago_id": IDS_MALOS}),
    *casos(
        pagos_repo.registrar_pago,
        {"pedido_id": 31, "metodo_pago": "tarjeta"},
        {"pedido_id": IDS_MALOS, "metodo_pago": ["bizum"]},
    ),
    *casos(
        usuarios_repo.ver_usuarios,
        {},
        {"email": [1, "  ", "x" * 255], "rol": ["root"], **PAGINACION},
    ),
    *casos(usuarios_repo.ver_usuario, {}, {"usuario_id": IDS_MALOS}),
    *casos(caja_repo.cierre_caja, {}, {"fecha": [1, "16/12/2026", "20261216"]}),
]


@pytest.mark.parametrize(("funcion", "argumentos"), CASOS)
def test_invalid_input_never_reaches_the_database(monkeypatch, funcion, argumentos):
    modulo = __import__(funcion.__module__, fromlist=["get_connection"])
    monkeypatch.setattr(modulo, "get_connection", lambda: pytest.fail("No debe conectar a MySQL."))

    with pytest.raises(ValidationError):
        funcion(**argumentos)
