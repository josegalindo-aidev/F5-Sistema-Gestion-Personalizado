"""Comprueba que la instalación local está lista para arrancar la aplicación.

    python scripts/comprobar_instalacion.py

Solo lee: no modifica `.env` ni la base de datos y no muestra ningún secreto.
Al final resume los errores y los avisos. Termina con código 1 si hay algún error y con 0
en caso contrario: los avisos no impiden arrancar.
"""

import socket
import sys
import tomllib
from importlib import import_module, metadata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
OK, AVISO, FALLO = "OK", "AVISO", "FALLO"

TABLAS = {
    "roles",
    "empleados",
    "clientes",
    "usuarios",
    "platos",
    "menus",
    "pedidos",
    "pedido_menu",
    "pagos",
}
PUERTO_WEB = 8000


def comprobar_python(version=sys.version_info):
    actual = f"{version[0]}.{version[1]}"

    if tuple(version[:2]) < (3, 11):
        return FALLO, "Python", f"Versión {actual}; se necesita 3.11 o superior."

    return OK, "Python", actual


def dependencias_del_proyecto():
    with open(RAIZ / "pyproject.toml", "rb") as archivo:
        return tomllib.load(archivo)["project"]["dependencies"]


def comprobar_dependencias(dependencias, version_instalada=metadata.version):
    problemas = []

    for dependencia in dependencias:
        nombre, _, version = dependencia.partition("==")

        try:
            instalada = version_instalada(nombre)
        except metadata.PackageNotFoundError:
            problemas.append(f"falta {nombre}")
            continue

        if version and instalada != version:
            problemas.append(f"{nombre} {instalada} (se espera {version})")

    try:
        import_module("restaurante")
    except ImportError:
        problemas.append("el paquete `restaurante` no está instalado")

    if problemas:
        detalle = "; ".join(problemas) + '. Ejecuta: python -m pip install -e ".[dev]"'
        return FALLO, "Dependencias", detalle

    return OK, "Dependencias", "Instaladas en las versiones del proyecto."


def comprobar_configuracion(settings, hay_env=True):
    """Valida las variables sin mostrar sus valores."""

    resultados = []

    if not hay_env:
        resultados.append((AVISO, "Archivo .env", "No existe. Copia .env.example a .env."))

    faltan = [
        nombre
        for nombre in ("DB_USER", "DB_PASSWORD", "DB_NAME")
        if not getattr(settings, nombre, None)
    ]

    if faltan:
        resultados.append((FALLO, "Base de datos en .env", "Faltan: " + ", ".join(faltan)))
    elif settings.DB_PASSWORD == "tu_contraseña":
        resultados.append((FALLO, "Base de datos en .env", "DB_PASSWORD sigue con el ejemplo."))
    else:
        resultados.append((OK, "Base de datos en .env", "Variables definidas."))

    clave = settings.JWT_SECRET_KEY or ""

    if len(clave.strip()) == 0 or len(clave.encode("utf-8")) < 32:
        detalle = (
            f"Tiene {len(clave.encode('utf-8'))} bytes; necesita 32 o más. Sin ella el inicio "
            "de sesión responde 500. Genera una: "
            'python -c "import secrets; print(secrets.token_hex(32))"'
        )
        resultados.append((FALLO, "JWT_SECRET_KEY", detalle))
    else:
        resultados.append((OK, "JWT_SECRET_KEY", "Longitud suficiente."))

    if settings.JWT_ALGORITHM != "HS256":
        resultados.append((FALLO, "JWT_ALGORITHM", "Debe ser HS256."))

    if settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
        resultados.append((FALLO, "JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "Debe ser mayor que 0."))

    return resultados


def explicar_error_mysql(error):
    causas = {
        1045: "Usuario o contraseña incorrectos (revisa DB_USER y DB_PASSWORD).",
        1044: "El usuario no tiene permisos sobre DB_NAME.",
        1049: "La base DB_NAME no existe: carga database/schema.sql.",
        2003: "No se puede conectar: ¿está arrancado MySQL en DB_HOST y DB_PORT?",
        2005: "DB_HOST no se reconoce.",
    }

    return causas.get(error.errno, f"Error de MySQL {error.errno}.")


def comprobar_base_de_datos(conectar):
    """Revisa conexión, esquema, datos de ejemplo y administrador."""

    import mysql.connector

    try:
        conexion = conectar()
    except mysql.connector.Error as error:
        return [(FALLO, "Conexión a MySQL", explicar_error_mysql(error))]

    resultados = [(OK, "Conexión a MySQL", "Correcta.")]

    try:
        cursor = conexion.cursor()
        cursor.execute("SHOW TABLES")
        faltan = TABLAS - {fila[0] for fila in cursor.fetchall()}

        if faltan:
            detalle = "Faltan: " + ", ".join(sorted(faltan)) + ". Carga database/schema.sql."
            return resultados + [(FALLO, "Esquema", detalle)]

        resultados.append((OK, "Esquema", "Las nueve tablas existen."))
        cursor.execute("SELECT (SELECT COUNT(*) FROM roles), (SELECT COUNT(*) FROM menus)")
        roles, menus = cursor.fetchone()

        if roles < 3 or menus == 0:
            resultados.append((FALLO, "Datos de ejemplo", "Carga database/seed.sql."))
        else:
            resultados.append((OK, "Datos de ejemplo", f"{roles} roles y {menus} menús."))

        cursor.execute(
            "SELECT COUNT(*) FROM usuarios u JOIN roles r ON u.rol_id = r.rol_id "
            "WHERE r.tipo_roles = 'admin'"
        )

        if cursor.fetchone()[0] == 0:
            resultados.append(
                (AVISO, "Administrador", "No hay ninguno: créalo (docs/despliegue.md, paso 6).")
            )
        else:
            resultados.append((OK, "Administrador", "Existe al menos uno."))
    except mysql.connector.Error as error:
        resultados.append((FALLO, "Consultas a MySQL", explicar_error_mysql(error)))
    finally:
        conexion.close()

    return resultados


def comprobar_puerto(puerto=PUERTO_WEB):
    with socket.socket() as conexion:
        conexion.settimeout(1)

        if conexion.connect_ex(("127.0.0.1", puerto)) == 0:
            detalle = "Ocupado: cierra el otro servidor (o es la aplicación ya arrancada)."
            return AVISO, f"Puerto {puerto}", detalle

    return OK, f"Puerto {puerto}", "Libre."


def reunir_comprobaciones():
    resultados = [comprobar_python()]

    if resultados[0][0] == FALLO:
        return resultados

    dependencias = comprobar_dependencias(dependencias_del_proyecto())
    resultados.append(dependencias)

    if dependencias[0] == FALLO:
        return resultados

    try:
        from restaurante.core.config import settings
    except ValueError:
        detalle = "DB_PORT y JWT_ACCESS_TOKEN_EXPIRE_MINUTES deben ser números."
        return resultados + [(FALLO, "Configuración", detalle)]

    resultados += comprobar_configuracion(settings, (RAIZ / ".env").exists())

    import mysql.connector

    resultados += comprobar_base_de_datos(
        lambda: mysql.connector.connect(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD,
            database=settings.DB_NAME,
            connection_timeout=5,
        )
    )
    resultados.append(comprobar_puerto())

    return resultados


def resumir(resultados):
    """Devuelve el resumen final: veredicto y lista de errores y avisos."""

    errores = [(nombre, detalle) for estado, nombre, detalle in resultados if estado == FALLO]
    avisos = [(nombre, detalle) for estado, nombre, detalle in resultados if estado == AVISO]
    veredicto = "NO LISTA" if errores else "LISTA CON AVISOS" if avisos else "LISTA"
    lineas = [f"{veredicto}: {len(errores)} error(es) y {len(avisos)} aviso(s)."]

    for titulo, grupo in (("Errores", errores), ("Avisos", avisos)):
        if grupo:
            lineas += ["", f"{titulo}:"] + [f"  - {nombre}: {detalle}" for nombre, detalle in grupo]

    return "\n".join(lineas)


def main():
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8", errors="replace")

    resultados = reunir_comprobaciones()

    for estado, nombre, detalle in resultados:
        print(f"[{estado:^5}] {nombre}: {detalle}")

    print("\n" + resumir(resultados))

    return 1 if any(estado == FALLO for estado, _, _ in resultados) else 0


if __name__ == "__main__":
    sys.exit(main())
