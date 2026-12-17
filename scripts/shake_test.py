"""Shake test: comprueba en pocos segundos que la aplicación arrancada responde.

    python scripts/shake_test.py                                  # sin credenciales
    python scripts/shake_test.py --admin-email admin@ejemplo.com  # con sesión
    python scripts/shake_test.py --admin-email ... --completo     # flujo de un pedido

Sin `--completo` no escribe datos. Con `--completo` crea un cliente y un pedido
pagado que PERMANECEN en la base de datos.

Con `--admin-email`, la contraseña se pide por teclado o se toma de
SHAKE_ADMIN_PASSWORD. Sin él, y solo contra este equipo, usa el administrador de
`cuentas_prueba.json` si existe.
Código de salida: 0 superado, 1 con fallos, 2 incompleto (faltan credenciales).
"""

import argparse
import json
import os
import re
import secrets
import sys
import time
from contextlib import contextmanager
from getpass import getpass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen

OK, FALLO, OMITIDO = "OK", "FALLO", "OMITIDO"
CUENTAS = Path(__file__).resolve().parents[1] / "cuentas_prueba.json"
PAGINAS = (
    "/web/",
    "/web/login.html",
    "/web/register.html",
    "/web/menus.html",
    "/web/platos.html",
    "/web/pedidos.html",
    "/web/cierre-caja.html",
)


class Fallo(Exception):
    """Una comprobación no ha dado el resultado esperado."""


def pedir_http(base):
    """Devuelve una función que llama a la aplicación y entrega (código, texto)."""

    def pedir(metodo, ruta, token=None, datos=None, formulario=None):
        cabeceras, cuerpo = {}, None

        if token:
            cabeceras["Authorization"] = f"Bearer {token}"
        if datos is not None:
            cabeceras["Content-Type"] = "application/json"
            cuerpo = json.dumps(datos).encode()
        if formulario is not None:
            cabeceras["Content-Type"] = "application/x-www-form-urlencoded"
            cuerpo = urlencode(formulario).encode()

        peticion = Request(urljoin(base, ruta), data=cuerpo, headers=cabeceras, method=metodo)

        try:
            with urlopen(peticion, timeout=20) as respuesta:
                return respuesta.status, respuesta.read().decode("utf-8", "replace")
        except HTTPError as error:
            return error.code, error.read().decode("utf-8", "replace")

    return pedir


def esperar(pedir, codigo, metodo, ruta, **opciones):
    obtenido, texto = pedir(metodo, ruta, **opciones)

    if obtenido != codigo:
        pista = " Revisa log/app.log." if obtenido >= 500 else ""
        raise Fallo(f"{metodo} {ruta} -> {obtenido}, se esperaba {codigo}.{pista}")

    return texto


def recursos_de(pagina, html):
    """Rutas locales de CSS, JavaScript y enlaces que una página referencia."""

    referencias = re.findall(r'(?:src|href)="([^"#?]+)"', html)
    rutas = {urlsplit(urljoin(f"http://app{pagina}", valor)) for valor in referencias}

    return {ruta.path for ruta in rutas if ruta.netloc == "app"}


def comprobar_servidor(pedir):
    esperar(pedir, 200, "GET", "/")
    esperar(pedir, 200, "GET", "/openapi.json")


def comprobar_web(pedir):
    recursos = set()

    for pagina in PAGINAS:
        recursos |= recursos_de(pagina, esperar(pedir, 200, "GET", pagina))

    for recurso in sorted(recursos - set(PAGINAS)):
        esperar(pedir, 200, "GET", recurso)


def comprobar_catalogo(pedir):
    if json.loads(esperar(pedir, 200, "GET", "/menus"))["total"] == 0:
        raise Fallo("No hay menús activos: carga database/seed.sql.")


def comprobar_protecciones(pedir):
    for ruta in ("/pedidos", "/caja/cierre", "/usuarios"):
        esperar(pedir, 401, "GET", ruta)

    credenciales = {"username": "nadie@example.com", "password": "clave-que-no-existe"}
    esperar(pedir, 401, "POST", "/auth/login", formulario=credenciales)


def iniciar_sesion(pedir, email, password):
    credenciales = {"username": email, "password": password}
    texto = esperar(pedir, 200, "POST", "/auth/login", formulario=credenciales)

    return json.loads(texto)["access_token"]


@contextmanager
def abrir_aviso(base, origen, token):
    """Abre el canal en tiempo real y espera la confirmación de identidad."""

    from websockets.sync.client import connect

    url = urljoin(base, "/ws").replace("http", "ws", 1)

    try:
        with connect(url, origin=origen, open_timeout=10) as canal:
            canal.send(token)
            recibir(canal, "conexion_exitosa")
            yield canal
    except Fallo:
        raise
    except Exception as error:
        raise Fallo(
            f"WebSocket no disponible ({type(error).__name__}). Solo admite el origen "
            "http://127.0.0.1:8000 o http://localhost:8000."
        ) from error


def recibir(canal, tipo):
    limite = time.monotonic() + 10

    while True:
        try:
            mensaje = json.loads(canal.recv(timeout=max(limite - time.monotonic(), 0)))
        except TimeoutError as error:
            raise Fallo(f"No llegó el aviso «{tipo}».") from error

        if mensaje.get("tipo") == tipo:
            return mensaje


def comprobar_sesion(pedir, base, origen, email, password):
    token = iniciar_sesion(pedir, email, password)

    if json.loads(esperar(pedir, 200, "GET", "/auth/me", token=token))["rol"] != "admin":
        raise Fallo("La cuenta indicada no es de administrador.")

    esperar(pedir, 200, "GET", "/caja/cierre", token=token)
    esperar(pedir, 200, "GET", "/exportaciones/caja", token=token)
    with abrir_aviso(base, origen, token):
        pass


def comprobar_pedido(pedir, base, origen, email, password):
    admin = iniciar_sesion(pedir, email, password)
    correo = f"shake-{int(time.time())}@example.com"
    clave = secrets.token_urlsafe(24)
    cliente = {"nombre": "Shake", "apellido": "Test", "email": correo, "password": clave}
    esperar(pedir, 201, "POST", "/clientes", datos=cliente)
    token = iniciar_sesion(pedir, correo, clave)
    menu = json.loads(esperar(pedir, 200, "GET", "/menus"))["datos"][0]["menu_id"]

    with abrir_aviso(base, origen, admin) as personal, abrir_aviso(base, origen, token) as propio:
        lineas = {"menus": [{"menu_id": menu, "cantidad": 1}]}
        pedido = json.loads(esperar(pedir, 201, "POST", "/pedidos", token=token, datos=lineas))
        ruta = f"/pedidos/{pedido['pedido_id']}"
        pago = {"metodo_pago": "tarjeta"}
        esperar(pedir, 201, "POST", f"{ruta}/pago", token=token, datos=pago)
        recibir(personal, "pedido_pagado")
        esperar(pedir, 200, "PATCH", f"{ruta}/asignacion", token=admin)
        recibir(propio, "pedido_confirmado")
        estado = {"estado": "finalizado"}
        esperar(pedir, 200, "PATCH", f"{ruta}/estado", token=admin, datos=estado)
        recibir(propio, "pedido_finalizado")


def ejecutar(nombre, prueba, *argumentos):
    try:
        prueba(*argumentos)
    except Fallo as error:
        return FALLO, nombre, str(error)
    except (URLError, OSError) as error:
        return FALLO, nombre, f"No hay conexión con la aplicación ({error})."
    except (ValueError, KeyError, IndexError) as error:
        return FALLO, nombre, f"Respuesta inesperada ({type(error).__name__})."

    return OK, nombre, ""


def recorrer(pedir, base, origen, email=None, password=None, completo=False):
    resultados = [
        ejecutar("Servidor y documentación", comprobar_servidor, pedir),
        ejecutar("Páginas y recursos web", comprobar_web, pedir),
        ejecutar("Catálogo desde MySQL", comprobar_catalogo, pedir),
        ejecutar("Rutas protegidas", comprobar_protecciones, pedir),
    ]
    con_sesion = [("Sesión, caja, CSV y tiempo real", comprobar_sesion)]
    flujo = [("Flujo de un pedido", comprobar_pedido)]

    for nombre, prueba in con_sesion + (flujo if completo else []):
        if email and password:
            resultados.append(ejecutar(nombre, prueba, pedir, base, origen, email, password))
        else:
            resultados.append(
                (OMITIDO, nombre, "Indica --admin-email o crea las cuentas de prueba.")
            )

    return resultados


def codigo_de_salida(resultados):
    estados = {estado for estado, _, _ in resultados}

    if FALLO in estados:
        return 1

    return 2 if OMITIDO in estados else 0


def credenciales(email, url, archivo=CUENTAS):
    """Administrador indicado o, contra este equipo, el de las cuentas de prueba."""

    if email:
        password = os.getenv("SHAKE_ADMIN_PASSWORD")
        return email, password or getpass("Contraseña del administrador: ")

    # Las contraseñas del archivo nunca se envían a otro equipo.
    local = urlsplit(url).hostname in ("127.0.0.1", "localhost", "::1")

    if not local or not archivo.exists():
        return None, None

    try:
        admin = json.loads(archivo.read_text(encoding="utf-8"))["admin"]
        return admin["email"], admin["password"]
    except (OSError, ValueError, KeyError):
        print(f"Aviso: no se puede leer {archivo.name}.")
        return None, None


def main(argumentos=None):
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8", errors="replace")

    opciones = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    opciones.add_argument("--url", default="http://127.0.0.1:8000")
    opciones.add_argument("--origen", help="Origen del WebSocket (por defecto, --url).")
    opciones.add_argument("--admin-email")
    opciones.add_argument("--completo", action="store_true", help="Crea datos permanentes.")
    args = opciones.parse_args(argumentos)
    base = args.url.rstrip("/")
    email, password = credenciales(args.admin_email, base)

    resultados = recorrer(
        pedir_http(base),
        base,
        args.origen or base,
        email,
        password,
        args.completo,
    )

    for estado, nombre, detalle in resultados:
        print(f"[{estado:^7}] {nombre}" + (f": {detalle}" if detalle else ""))

    codigo = codigo_de_salida(resultados)
    print("\n" + {0: "SUPERADO", 1: "NO SUPERADO", 2: "INCOMPLETO"}[codigo])

    return codigo


if __name__ == "__main__":
    sys.exit(main())
