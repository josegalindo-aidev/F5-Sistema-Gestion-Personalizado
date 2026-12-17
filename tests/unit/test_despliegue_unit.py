"""Pruebas de las herramientas de instalación y del shake test."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import mysql.connector
import pytest

from restaurante.core.config import settings
from restaurante.core.exceptions import AuthenticationError, ConflictError

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
pytestmark = pytest.mark.unit


def cargar(nombre):
    spec = importlib.util.spec_from_file_location(nombre, SCRIPTS / f"{nombre}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)

    return modulo


instalacion = cargar("comprobar_instalacion")
shake = cargar("shake_test")


def configuracion(**cambios):
    valores = {
        "DB_USER": "app",
        "DB_PASSWORD": "secreta",
        "DB_NAME": "restaurante",
        "JWT_SECRET_KEY": "x" * 64,
        "JWT_ALGORITHM": "HS256",
        "JWT_ACCESS_TOKEN_EXPIRE_MINUTES": 30,
    }

    return SimpleNamespace(**(valores | cambios))


def fallos(resultados):
    return [nombre for estado, nombre, _ in resultados if estado == "FALLO"]


def test_valid_configuration_has_no_failures():
    assert fallos(instalacion.comprobar_configuracion(configuracion())) == []


@pytest.mark.parametrize("clave", [None, "", "corta-de-20-caracter", " " * 40])
def test_short_or_missing_jwt_secret_fails_without_showing_it(clave):
    resultados = instalacion.comprobar_configuracion(configuracion(JWT_SECRET_KEY=clave))

    assert fallos(resultados) == ["JWT_SECRET_KEY"]
    assert not (clave or "").strip() or all(clave not in texto for _, _, texto in resultados)


def test_example_password_is_rejected():
    resultados = instalacion.comprobar_configuracion(configuracion(DB_PASSWORD="tu_contraseña"))

    assert fallos(resultados) == ["Base de datos en .env"]


def test_old_python_fails():
    assert instalacion.comprobar_python((3, 10))[0] == "FALLO"


def test_wrong_dependency_version_fails():
    estado, _, detalle = instalacion.comprobar_dependencias(["fastapi==1.0"], lambda _: "0.9")

    assert estado == "FALLO"
    assert "se espera 1.0" in detalle


def test_wrong_mysql_password_is_explained():
    def conectar():
        raise mysql.connector.Error(errno=1045, msg="denied")

    [(estado, _, detalle)] = instalacion.comprobar_base_de_datos(conectar)

    assert estado == "FALLO"
    assert "DB_PASSWORD" in detalle


def test_page_resources_are_local_only():
    html = '<link href="a.css"><script src="/web/b.js"></script><a href="https://x.test/c">c</a>'

    assert shake.recursos_de("/web/login.html", html) == {"/web/a.css", "/web/b.js"}


def test_server_error_points_to_the_log():
    with pytest.raises(shake.Fallo, match="log/app.log"):
        shake.esperar(lambda *_: (500, ""), 200, "GET", "/menus")


def test_without_credentials_the_result_is_incomplete():
    respuestas = {"/menus": (200, '{"total": 1}')}

    def pedir(metodo, ruta, **_):
        if ruta in ("/pedidos", "/caja/cierre", "/usuarios", "/auth/login"):
            return 401, ""

        return respuestas.get(ruta, (200, ""))

    resultados = shake.recorrer(pedir, "http://app", "http://app")

    assert fallos(resultados) == []
    assert shake.codigo_de_salida(resultados) == 2


def test_unreachable_application_fails():
    def pedir(*_, **__):
        raise OSError("conexión rechazada")

    assert shake.codigo_de_salida(shake.recorrer(pedir, "http://app", "http://app")) == 1


@pytest.mark.parametrize(
    ("estados", "veredicto"),
    [
        (["OK"], "LISTA: 0 error(es) y 0 aviso(s)."),
        (["OK", "AVISO"], "LISTA CON AVISOS: 0 error(es) y 1 aviso(s)."),
        (["FALLO", "AVISO"], "NO LISTA: 1 error(es) y 1 aviso(s)."),
    ],
)
def test_summary_counts_and_lists_errors_and_warnings(estados, veredicto):
    resultados = [(estado, f"Prueba {estado}", "detalle") for estado in estados]
    resumen = instalacion.resumir(resultados)

    assert resumen.splitlines()[0] == veredicto

    for estado in ("FALLO", "AVISO"):
        assert (f"  - Prueba {estado}: detalle" in resumen) == (estado in estados)


cuentas = cargar("crear_cuentas_prueba")


def test_template_has_no_passwords_and_local_file_is_ignored():
    plantilla = json.loads(cuentas.PLANTILLA.read_text(encoding="utf-8"))

    assert [cuenta["password"] for cuenta in plantilla.values()] == ["", "", ""]
    assert "cuentas_prueba.json" in (SCRIPTS.parent / ".gitignore").read_text(encoding="utf-8")


def test_generated_passwords_are_kept_between_runs(tmp_path):
    archivo = tmp_path / "cuentas.json"
    primera = cuentas.preparar_archivo(archivo=archivo)

    assert cuentas.preparar_archivo(archivo=archivo) == primera
    assert len({cuenta["password"] for cuenta in primera.values()}) == 3
    assert all(len(cuenta["password"]) >= 15 for cuenta in primera.values())


def test_existing_account_with_another_password_is_reported():
    def ya_existe(**_):
        raise ConflictError("existe")

    def rechazar(*_):
        raise AuthenticationError("no coincide")

    datos = {"admin": {"email": "a@example.com", "password": "x" * 20}}
    [(_, _, estado)] = cuentas.crear_cuentas(datos, ya_existe, ya_existe, rechazar)

    assert estado == "ya existía con otra contraseña"


def test_remote_database_is_rejected(monkeypatch, capsys):
    monkeypatch.setattr(settings, "DB_HOST", "db.example.com")
    monkeypatch.setattr(cuentas, "preparar_archivo", lambda: pytest.fail("no debe escribir"))
    monkeypatch.setattr(cuentas.sys.stdout, "reconfigure", lambda **_: None, raising=False)
    monkeypatch.setattr(cuentas.sys.stderr, "reconfigure", lambda **_: None, raising=False)

    assert cuentas.main(["--si"]) == 1
    assert "solo se crean en local" in capsys.readouterr().out


def test_test_accounts_are_only_used_against_this_computer(tmp_path):
    archivo = tmp_path / "cuentas.json"
    cuentas.preparar_archivo(archivo=archivo)

    email, password = shake.credenciales(None, "http://127.0.0.1:8000", archivo)

    assert email == "admin.prueba@example.com" and password
    assert shake.credenciales(None, "http://app.example.com", archivo) == (None, None)
