"""Contrato HTTP de las rutas: llamada al backend, traducción de errores y permisos.

Las funciones de los repositorios se sustituyen por dobles; no se accede a MySQL.
"""

from decimal import Decimal
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from restaurante.api.dependencies import get_current_user
from restaurante.api.routes import (
    authentication,
    caja,
    clientes,
    empleados,
    exportaciones,
    menus,
    pagos,
    pedidos,
    platos,
    usuarios,
)
from restaurante.core.exceptions import (
    AuthenticationError,
    ConflictError,
    DatabaseError,
    NotFoundError,
    RestauranteError,
    ValidationError,
)
from restaurante.main import app

pytestmark = pytest.mark.unit

ADMIN = {"usuario_id": 1, "rol": "admin", "cliente_id": None, "empleado_id": 3}
EMPLEADO = {"usuario_id": 2, "rol": "empleado", "cliente_id": None, "empleado_id": 4}
CLIENTE = {"usuario_id": 3, "rol": "cliente", "cliente_id": 7, "empleado_id": None}

PERSONA = {"nombre": "Ana", "apellido": "Ejemplo", "email": "ana@example.com", "telefono": None}
UN_CLIENTE = PERSONA | {"cliente_id": 7}
UN_EMPLEADO = PERSONA | {"empleado_id": 4, "rol": "empleado"}
UN_USUARIO = CLIENTE | {"email": "ana@example.com"}
LISTA = {"total": 0, "limit": 10, "offset": 0, "datos": []}
PAGINA = {"limit": 10, "offset": 0}
PEDIDO = {"pedido_id": 31, "cliente_id": 7}
CLAVE = "clave-de-prueba-larga"

SOLO_VALIDACION = (ValidationError, DatabaseError)
CONSULTA = (ValidationError, NotFoundError, DatabaseError)
ALTA = (ValidationError, ConflictError, DatabaseError)
CAMBIO = (ValidationError, NotFoundError, ConflictError, DatabaseError)
CODIGOS = {ValidationError: 400, NotFoundError: 404, ConflictError: 409, DatabaseError: 500}


def ruta(
    modulo, backend, metodo, url, usuario, errores, argumentos, *, cuerpo=None, devuelve, codigo=200
):
    return pytest.param(
        {
            "modulo": modulo,
            "backend": backend,
            "metodo": metodo,
            "url": url,
            "usuario": usuario,
            "errores": errores,
            "argumentos": argumentos,
            "cuerpo": cuerpo,
            "devuelve": devuelve,
            "codigo": codigo,
        },
        id=f"{metodo.upper()} {url}",
    )


def args(*posicionales, **nombrados):
    return posicionales, nombrados


RUTAS = [
    ruta(
        caja,
        "cierre_caja",
        "get",
        "/caja/cierre?fecha=2026-12-16",
        ADMIN,
        SOLO_VALIDACION,
        args(fecha="2026-12-16"),
        devuelve={"total": "24.00"},
    ),
    ruta(
        pagos,
        "ver_pagos",
        "get",
        "/pagos?pedido_id=31&metodo_pago=tarjeta",
        ADMIN,
        SOLO_VALIDACION,
        args(
            pedido_id=31,
            cliente_id=None,
            metodo_pago="tarjeta",
            fecha_desde=None,
            fecha_hasta=None,
            **PAGINA,
        ),
        devuelve=LISTA,
    ),
    ruta(
        usuarios,
        "ver_usuarios",
        "get",
        "/usuarios?rol=cliente",
        ADMIN,
        SOLO_VALIDACION,
        args(email=None, rol="cliente", **PAGINA),
        devuelve=LISTA,
    ),
    ruta(
        usuarios,
        "ver_usuario",
        "get",
        "/usuarios/3",
        ADMIN,
        CONSULTA,
        args(3),
        devuelve=UN_USUARIO,
    ),
    ruta(
        usuarios,
        "ver_roles",
        "get",
        "/roles",
        ADMIN,
        (DatabaseError,),
        args(),
        devuelve=[{"rol_id": 1, "rol": "cliente"}],
    ),
    ruta(
        empleados,
        "ver_empleados",
        "get",
        "/empleados?nombre=Ana",
        ADMIN,
        SOLO_VALIDACION,
        args(nombre="Ana", apellido=None, rol=None, **PAGINA),
        devuelve=LISTA,
    ),
    ruta(
        empleados,
        "ver_empleado",
        "get",
        "/empleados/4",
        EMPLEADO,
        CONSULTA,
        args(4),
        devuelve=UN_EMPLEADO,
    ),
    ruta(
        empleados,
        "registrar_empleado",
        "post",
        "/empleados",
        ADMIN,
        ALTA,
        args(**PERSONA, rol="empleado", password=CLAVE),
        cuerpo={
            "nombre": "Ana",
            "apellido": "Ejemplo",
            "email": "ana@example.com",
            "password": CLAVE,
        },
        devuelve=UN_EMPLEADO,
        codigo=201,
    ),
    ruta(
        empleados,
        "actualizar_empleado",
        "patch",
        "/empleados/4",
        ADMIN,
        CAMBIO,
        args(empleado_id=4, nombre="Eva"),
        cuerpo={"nombre": "Eva"},
        devuelve=UN_EMPLEADO,
    ),
    ruta(
        empleados,
        "eliminar_empleado",
        "delete",
        "/empleados/4",
        ADMIN,
        CAMBIO,
        args(4),
        devuelve=UN_EMPLEADO,
    ),
    ruta(
        clientes,
        "ver_clientes",
        "get",
        "/clientes?apellido=Ejemplo",
        ADMIN,
        SOLO_VALIDACION,
        args(nombre=None, apellido="Ejemplo", **PAGINA),
        devuelve=LISTA,
    ),
    ruta(
        clientes,
        "ver_cliente",
        "get",
        "/clientes/7",
        CLIENTE,
        CONSULTA,
        args(7),
        devuelve=UN_CLIENTE,
    ),
    ruta(
        clientes,
        "actualizar_cliente",
        "patch",
        "/clientes/7",
        CLIENTE,
        CAMBIO,
        args(cliente_id=7, telefono="600000000"),
        cuerpo={"telefono": "600000000"},
        devuelve=UN_CLIENTE,
    ),
    ruta(
        clientes,
        "eliminar_cliente",
        "delete",
        "/clientes/7",
        ADMIN,
        CAMBIO,
        args(7),
        devuelve=UN_CLIENTE,
    ),
    ruta(
        platos,
        "ver_platos",
        "get",
        "/platos?tipo=postre",
        EMPLEADO,
        SOLO_VALIDACION,
        args(tipo="postre", disponible=None, **PAGINA),
        devuelve=LISTA,
    ),
    ruta(
        platos,
        "ver_plato",
        "get",
        "/platos/5",
        EMPLEADO,
        CONSULTA,
        args(5),
        devuelve={"plato_id": 5},
    ),
    ruta(
        platos,
        "crear_plato",
        "post",
        "/platos",
        ADMIN,
        SOLO_VALIDACION,
        args(nombre_plato="Flan", tipo="postre", precio=Decimal("3.50"), disponible=1),
        cuerpo={"nombre_plato": "Flan", "tipo": "postre", "precio": "3.50"},
        devuelve={"plato_id": 5},
        codigo=201,
    ),
    ruta(
        platos,
        "actualizar_plato",
        "patch",
        "/platos/5",
        ADMIN,
        CAMBIO,
        args(plato_id=5, nombre_plato=None, tipo=None, precio=None, disponible=0),
        cuerpo={"disponible": 0},
        devuelve={"plato_id": 5},
    ),
    ruta(
        platos,
        "eliminar_plato",
        "delete",
        "/platos/5",
        ADMIN,
        CAMBIO,
        args(5),
        devuelve={"plato_id": 5},
    ),
    ruta(
        pedidos,
        "ver_pedidos",
        "get",
        "/pedidos?estado=pendiente",
        CLIENTE,
        SOLO_VALIDACION,
        args(
            cliente_id=7,
            empleado_id=None,
            estado="pendiente",
            fecha=None,
            sin_asignar=False,
            **PAGINA,
        ),
        devuelve=LISTA,
    ),
    ruta(pedidos, "ver_pedido", "get", "/pedidos/31", CLIENTE, CONSULTA, args(31), devuelve=PEDIDO),
    ruta(
        pedidos,
        "crear_pedido",
        "post",
        "/pedidos",
        CLIENTE,
        CAMBIO,
        args(cliente_id=7, menus=[{"menu_id": 5, "cantidad": 2}]),
        cuerpo={"menus": [{"menu_id": 5, "cantidad": 2}]},
        devuelve=PEDIDO,
        codigo=201,
    ),
    ruta(
        pedidos,
        "reclamar_pedido",
        "patch",
        "/pedidos/31/asignacion",
        EMPLEADO,
        CAMBIO,
        args(pedido_id=31, empleado_id=4),
        devuelve=PEDIDO,
    ),
    ruta(
        pedidos,
        "finalizar_pedido",
        "patch",
        "/pedidos/31/estado",
        EMPLEADO,
        CAMBIO,
        args(pedido_id=31, empleado_id=4),
        cuerpo={"estado": "finalizado"},
        devuelve=PEDIDO,
    ),
    ruta(
        menus,
        "crear_menu",
        "post",
        "/menus",
        ADMIN,
        CAMBIO,
        args(
            nombre_menu="Diario",
            entrante=1,
            principal=2,
            postre=3,
            bebida=4,
            menu_precio=Decimal("15.50"),
            menu_activo=0,
        ),
        cuerpo={
            "nombre_menu": "Diario",
            "entrante": 1,
            "principal": 2,
            "postre": 3,
            "bebida": 4,
            "menu_precio": "15.50",
        },
        devuelve={"menu_id": 9},
        codigo=201,
    ),
    ruta(
        menus,
        "actualizar_menu",
        "patch",
        "/menus/9",
        ADMIN,
        CAMBIO,
        args(menu_id=9, nombre_menu="Nuevo"),
        cuerpo={"nombre_menu": "Nuevo"},
        devuelve={"menu_id": 9},
    ),
    ruta(
        menus,
        "actualizar_menu",
        "delete",
        "/menus/9",
        ADMIN,
        CAMBIO,
        args(menu_id=9, menu_activo=0),
        devuelve={"menu_id": 9},
    ),
]


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def iniciar_sesion(usuario):
    app.dependency_overrides[get_current_user] = lambda: usuario


def doble(monkeypatch, modulo, nombre, **opciones):
    mock = Mock(**opciones)
    monkeypatch.setattr(modulo, nombre, mock)
    return mock


def llamar(client, caso):
    return client.request(caso["metodo"], caso["url"], json=caso["cuerpo"])


@pytest.mark.parametrize("caso", RUTAS)
def test_route_passes_arguments_to_backend(monkeypatch, client, caso):
    iniciar_sesion(caso["usuario"])
    backend = doble(monkeypatch, caso["modulo"], caso["backend"], return_value=caso["devuelve"])

    respuesta = llamar(client, caso)

    assert respuesta.status_code == caso["codigo"]
    posicionales, nombrados = caso["argumentos"]
    backend.assert_called_once_with(*posicionales, **nombrados)


@pytest.mark.parametrize("caso", RUTAS)
def test_route_translates_backend_errors(monkeypatch, client, caso):
    iniciar_sesion(caso["usuario"])

    for error in caso["errores"]:
        doble(monkeypatch, caso["modulo"], caso["backend"], side_effect=error("detalle"))

        respuesta = llamar(client, caso)

        assert respuesta.status_code == CODIGOS[error], error.__name__
        esperado = "Error interno de base de datos." if error is DatabaseError else "detalle"
        assert respuesta.json()["detail"] == esperado


@pytest.mark.parametrize("caso", RUTAS)
def test_route_requires_session(monkeypatch, client, caso):
    backend = doble(monkeypatch, caso["modulo"], caso["backend"])

    assert llamar(client, caso).status_code == 401
    backend.assert_not_called()


# --- Permisos y propiedad de los recursos ------------------------------------


@pytest.mark.parametrize(
    ("usuario", "metodo", "url"),
    [
        (CLIENTE, "get", "/caja/cierre"),
        (EMPLEADO, "get", "/pagos"),
        (EMPLEADO, "get", "/usuarios"),
        (EMPLEADO, "get", "/empleados"),
        (EMPLEADO, "get", "/empleados/99"),
        (EMPLEADO, "get", "/clientes"),
        (EMPLEADO, "delete", "/clientes/7"),
        (CLIENTE, "get", "/clientes/8"),
        (CLIENTE, "get", "/exportaciones/pagos"),
        (EMPLEADO, "delete", "/menus/9"),
        (CLIENTE, "patch", "/pedidos/31/asignacion"),
        (CLIENTE, "get", "/pedidos?sin_asignar=true"),
    ],
)
def test_forbidden_access(client, usuario, metodo, url):
    iniciar_sesion(usuario)

    assert client.request(metodo, url).status_code == 403


# --- Pedidos de otro cliente y pagos -----------------------------------------


@pytest.mark.parametrize(
    ("metodo", "url", "cuerpo"),
    [
        ("get", "/pedidos/31", None),
        ("delete", "/pedidos/31", None),
        ("get", "/pedidos/31/pago", None),
        ("post", "/pedidos/31/pago", {"metodo_pago": "tarjeta"}),
    ],
)
def test_customer_cannot_touch_another_customers_order(monkeypatch, client, metodo, url, cuerpo):
    iniciar_sesion(CLIENTE)
    doble(monkeypatch, pedidos, "ver_pedido", return_value=PEDIDO | {"cliente_id": 99})
    acciones = [
        doble(monkeypatch, pedidos, nombre)
        for nombre in ("eliminar_pedido", "registrar_pago", "ver_pagos")
    ]

    assert client.request(metodo, url, json=cuerpo).status_code == 403
    for accion in acciones:
        accion.assert_not_called()


@pytest.mark.parametrize(
    ("metodo", "url", "cuerpo", "backend", "codigo", "errores"),
    [
        ("delete", "/pedidos/31", None, "eliminar_pedido", 200, CAMBIO),
        ("post", "/pedidos/31/pago", {"metodo_pago": "tarjeta"}, "registrar_pago", 201, CAMBIO),
        ("get", "/pedidos/31/pago", None, "ver_pagos", 200, CONSULTA),
    ],
)
def test_own_order_actions_and_errors(
    monkeypatch, client, metodo, url, cuerpo, backend, codigo, errores
):
    iniciar_sesion(CLIENTE)
    doble(monkeypatch, pedidos, "ver_pedido", return_value=PEDIDO)
    doble(monkeypatch, pedidos, backend, return_value={"datos": [{"pago_id": 41}]})

    assert client.request(metodo, url, json=cuerpo).status_code == codigo

    for error in errores:
        doble(monkeypatch, pedidos, backend, side_effect=error("detalle"))
        assert client.request(metodo, url, json=cuerpo).status_code == CODIGOS[error]


def test_order_without_payment_returns_404(monkeypatch, client):
    iniciar_sesion(CLIENTE)
    doble(monkeypatch, pedidos, "ver_pedido", return_value=PEDIDO)
    doble(monkeypatch, pedidos, "ver_pagos", return_value={"datos": []})

    assert client.get("/pedidos/31/pago").status_code == 404


# --- Exportaciones -----------------------------------------------------------


@pytest.mark.parametrize(
    ("recurso", "backend"),
    [
        ("pedidos", "exportar_pedidos"),
        ("pagos", "exportar_pagos"),
        ("caja", "exportar_cierre_caja"),
    ],
)
def test_export_returns_csv_and_translates_errors(monkeypatch, client, recurso, backend):
    iniciar_sesion(ADMIN)
    doble(monkeypatch, exportaciones, backend, return_value="a,b\n1,2\n")

    respuesta = client.get(f"/exportaciones/{recurso}")

    assert respuesta.text == "a,b\n1,2\n"
    assert respuesta.headers["content-type"].startswith("text/csv")
    assert f'filename="{recurso}.csv"' in respuesta.headers["content-disposition"]

    for error in SOLO_VALIDACION:
        doble(monkeypatch, exportaciones, backend, side_effect=error("detalle"))
        assert client.get(f"/exportaciones/{recurso}").status_code == CODIGOS[error]


# --- Inicio de sesión --------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "codigo"),
    [
        (ValidationError, 400),
        (AuthenticationError, 401),
        (DatabaseError, 500),
        (RestauranteError, 500),
    ],
)
def test_login_translates_errors(monkeypatch, client, error, codigo):
    doble(monkeypatch, authentication, "autenticar_usuario", side_effect=error("detalle"))

    respuesta = client.post("/auth/login", data={"username": "ana@example.com", "password": CLAVE})

    assert respuesta.status_code == codigo


# --- Menús: visibilidad para visitantes y clientes ----------------------------


@pytest.mark.parametrize("usuario", [None, CLIENTE], ids=["visitante", "cliente"])
def test_public_access_only_sees_active_menus(monkeypatch, client, usuario):
    app.dependency_overrides[menus.usuario_opcional] = lambda: usuario
    listar = doble(monkeypatch, menus, "ver_menus", return_value=LISTA)
    doble(monkeypatch, menus, "ver_menu", return_value={"menu_id": 9, "menu_activo": 0})

    assert client.get("/menus?menu_activo=0").status_code == 403
    listar.assert_not_called()
    assert client.get("/menus").status_code == 200
    listar.assert_called_once_with(menu_activo=1, **PAGINA)
    assert client.get("/menus/9").status_code == 404


@pytest.mark.parametrize(
    ("url", "backend", "errores"),
    [("/menus", "ver_menus", SOLO_VALIDACION), ("/menus/9", "ver_menu", CONSULTA)],
)
def test_menu_queries_translate_errors(monkeypatch, client, url, backend, errores):
    app.dependency_overrides[menus.usuario_opcional] = lambda: ADMIN

    for error in errores:
        doble(monkeypatch, menus, backend, side_effect=error("detalle"))
        assert client.get(url).status_code == CODIGOS[error]
