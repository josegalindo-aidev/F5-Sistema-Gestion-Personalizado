"""Crea cuentas ficticias de administrador, empleado y cliente para probar en local.

    python scripts/crear_cuentas_prueba.py

Genera `cuentas_prueba.json` (ignorado por Git) a partir de
`cuentas_prueba.example.json`, con una contraseña aleatoria por cuenta, y crea en
MySQL las que no existan. No cambia las cuentas existentes.

Solo para pruebas: no lo uses en una instalación real.
"""

import argparse
import json
import secrets
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PLANTILLA = RAIZ / "cuentas_prueba.example.json"
ARCHIVO = RAIZ / "cuentas_prueba.json"
EQUIPOS_LOCALES = {"localhost", "127.0.0.1", "::1"}


def preparar_archivo(plantilla=PLANTILLA, archivo=ARCHIVO):
    """Lee el archivo local o lo crea; solo rellena las contraseñas vacías."""

    origen = archivo if archivo.exists() else plantilla
    cuentas = json.loads(origen.read_text(encoding="utf-8"))

    for cuenta in cuentas.values():
        cuenta["password"] = cuenta["password"] or secrets.token_urlsafe(18)

    texto = json.dumps(cuentas, indent=2, ensure_ascii=False) + "\n"
    archivo.write_text(texto, encoding="utf-8")

    return cuentas


def crear_cuentas(cuentas, registrar_empleado, registrar_cliente, autenticar):
    """Crea cada cuenta y devuelve (rol, email, estado)."""

    from restaurante.core.exceptions import AuthenticationError, ConflictError

    resultados = []

    for rol, cuenta in cuentas.items():
        try:
            if rol == "cliente":
                registrar_cliente(**cuenta)
            else:
                registrar_empleado(**cuenta, rol=rol)
            estado = "creada"
        except ConflictError:
            try:
                autenticar(cuenta["email"], cuenta["password"])
                estado = "ya existía"
            except AuthenticationError:
                estado = "ya existía con otra contraseña"

        resultados.append((rol, cuenta["email"], estado))

    return resultados


def main(argumentos=None):
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8", errors="replace")

    opciones = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    opciones.add_argument("--si", action="store_true", help="No pide confirmación.")
    args = opciones.parse_args(argumentos)

    from restaurante.core.authentication import autenticar_usuario
    from restaurante.core.config import settings
    from restaurante.core.exceptions import RestauranteError
    from restaurante.repositories.clientes import registrar_cliente
    from restaurante.repositories.empleados import registrar_empleado

    if settings.DB_HOST not in EQUIPOS_LOCALES:
        print("DB_HOST no es este equipo: las cuentas de prueba solo se crean en local.")
        return 1

    destino = f"{settings.DB_NAME} en {settings.DB_HOST}:{settings.DB_PORT}"

    if not args.si:
        print(f"Se crearán cuentas de PRUEBA, con un administrador, en {destino}.")

        if input("Escribe «si» para continuar: ").strip().lower() not in ("si", "sí"):
            print("Cancelado.")
            return 1

    try:
        resultados = crear_cuentas(
            preparar_archivo(), registrar_empleado, registrar_cliente, autenticar_usuario
        )
    except RestauranteError as error:
        print(f"No se han podido crear: {error} Ejecuta scripts/comprobar_instalacion.py.")
        return 1

    for rol, email, estado in resultados:
        print(f"{rol:9} {email}: {estado}")

    print(f"\nContraseñas en {ARCHIVO.name}.")

    return 1 if any("otra contraseña" in estado for _, _, estado in resultados) else 0


if __name__ == "__main__":
    sys.exit(main())
