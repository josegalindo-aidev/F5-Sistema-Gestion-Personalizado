"""Ejecuta las pruebas unitarias y de integración y genera un informe de cumplimiento.

Uso (desde cualquier carpeta, con el entorno virtual del proyecto activado):

    python scripts/informe_pruebas.py                 # MySQL temporal en Docker
    python scripts/informe_pruebas.py --bd entorno    # MySQL configurado en .env
    python scripts/informe_pruebas.py --solo unit     # una sola suite

Genera `informes/informe_pruebas.json` e `informes/informe_pruebas.md`.

Códigos de salida:
    0  CUMPLE: todas las pruebas pasan y la cobertura alcanza el mínimo.
    1  NO CUMPLE: hay pruebas sin superar o falta cobertura.
    2  INCOMPLETO: alguna suite no se ha ejecutado.
"""

import argparse
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SUITES = {"unit": "Unitarias", "integration": "Integración"}
IMAGEN_MYSQL = "mysql:8.4"
CODIGOS_SALIDA = {"CUMPLE": 0, "NO CUMPLE": 1, "INCOMPLETO": 2}


class SuiteNoDisponible(Exception):
    """No se dan las condiciones para ejecutar una suite."""


# ------------------------------------------------------------
# Base de datos para las pruebas de integración
# ------------------------------------------------------------


def docker(*args, **opciones):
    return subprocess.run(["docker", *args], capture_output=True, text=True, **opciones)


@contextmanager
def mysql_temporal():
    """Levanta un MySQL desechable con el esquema y los datos de ejemplo.

    No toca ninguna base de datos existente y se elimina al terminar.
    """

    if shutil.which("docker") is None or docker("info").returncode != 0:
        raise SuiteNoDisponible("Docker no está disponible. Arráncalo o usa --bd entorno.")

    nombre = f"informe-pruebas-{secrets.token_hex(4)}"
    clave = secrets.token_hex(16)

    # La contraseña viaja por el entorno para no quedar en la lista de procesos.
    arranque = docker(
        "run", "-d", "--rm", "--name", nombre,
        "-e", "MYSQL_ROOT_PASSWORD", "-e", "MYSQL_DATABASE=restaurante",
        "-p", "127.0.0.1::3306", IMAGEN_MYSQL,
        env=os.environ | {"MYSQL_ROOT_PASSWORD": clave},
    )  # fmt: skip

    if arranque.returncode != 0:
        raise SuiteNoDisponible(f"No se ha podido crear MySQL: {arranque.stderr.strip()}")

    def cliente(programa, *args, **opciones):
        return docker(
            "exec", "-i", "-e", "MYSQL_PWD", nombre, programa, "-uroot", *args,
            env=os.environ | {"MYSQL_PWD": clave},
            **opciones,
        )  # fmt: skip

    try:
        limite = time.monotonic() + 180

        # Se comprueba por TCP: durante la inicialización MySQL aún no escucha en red.
        while cliente("mysqladmin", "-h127.0.0.1", "ping").returncode != 0:
            if time.monotonic() > limite:
                raise SuiteNoDisponible("MySQL no ha arrancado en 180 segundos.")
            time.sleep(2)

        for guion in ("schema.sql", "seed.sql"):
            sql = (RAIZ / "database" / guion).read_text(encoding="utf-8")
            carga = cliente("mysql", "--default-character-set=utf8mb4", input=sql)

            if carga.returncode != 0:
                raise SuiteNoDisponible(f"Error al cargar {guion}: {carga.stderr.strip()}")

        puerto = docker("port", nombre, "3306").stdout.split()[0].rsplit(":", 1)[1]

        yield {
            "DB_HOST": "127.0.0.1",
            "DB_PORT": puerto,
            "DB_USER": "root",
            "DB_PASSWORD": clave,
            "DB_NAME": "restaurante",
            # Autoriza las pruebas que borran datos: esta base es desechable.
            "PRUEBAS_BD_DESECHABLE": "1",
        }
    finally:
        docker("stop", nombre)


# ------------------------------------------------------------
# Ejecución y lectura de resultados
# ------------------------------------------------------------


def leer_junit(ruta):
    """Resume el informe JUnit que genera pytest."""

    casos = list(ET.parse(ruta).getroot().iter("testcase"))
    fallidas, omitidas = [], 0

    for caso in casos:
        if caso.find("failure") is not None or caso.find("error") is not None:
            fallidas.append(f"{caso.get('classname')}::{caso.get('name')}")
        elif caso.find("skipped") is not None:
            omitidas += 1

    total = len(casos)
    superadas = total - len(fallidas) - omitidas

    return {
        "ejecutada": True,
        "total": total,
        "superadas": superadas,
        "fallidas": len(fallidas),
        "omitidas": omitidas,
        "cumplimiento": round(100 * superadas / total, 1) if total else 0.0,
        "segundos": round(sum(float(caso.get("time", 0)) for caso in casos), 2),
        "pruebas_fallidas": fallidas,
    }


def porcentaje(cubierto, total):
    return round(100 * cubierto / total, 1) if total else 100.0


def resumir_cobertura(informe):
    """Obtiene la cobertura global y por capa a partir del JSON de coverage."""

    capas = {}

    for fichero, datos in informe["files"].items():
        partes = Path(fichero).parts
        relativas = partes[partes.index("restaurante") + 1 :]
        capa = relativas[0] if len(relativas) > 1 else "(raíz)"
        resumen = datos["summary"]
        acumulado = capas.setdefault(capa, [0, 0])
        acumulado[0] += resumen["covered_lines"] + resumen["covered_branches"]
        acumulado[1] += resumen["num_statements"] + resumen["num_branches"]

    totales = informe["totals"]

    return {
        "total": round(totales["percent_covered"], 1),
        "lineas": porcentaje(totales["covered_lines"], totales["num_statements"]),
        "ramas": porcentaje(totales["covered_branches"], totales["num_branches"]),
        "capas": {capa: porcentaje(*valores) for capa, valores in sorted(capas.items())},
    }


def coverage(temporal, *args):
    subprocess.run(
        [sys.executable, "-m", "coverage", *args],
        cwd=RAIZ,
        check=True,
        capture_output=True,
        env=os.environ | {"COVERAGE_FILE": str(temporal / ".coverage")},
    )


def cobertura_de(temporal, datos):
    """Calcula la cobertura de uno o varios ficheros de datos."""

    coverage(temporal, "combine", "--keep", *[str(fichero) for fichero in datos])
    salida = temporal / "cobertura.json"
    coverage(temporal, "json", "-o", str(salida), "--fail-under=0")

    return resumir_cobertura(json.loads(salida.read_text(encoding="utf-8")))


def ejecutar_suite(marcador, temporal, entorno):
    """Ejecuta una suite con pytest, mostrando su salida."""

    junit = temporal / f"{marcador}.xml"
    datos = temporal / f"datos.{marcador}"

    print(f"\n=== Pruebas: {SUITES[marcador]} ===", flush=True)

    proceso = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-m", marcador, "-q", "-p", "no:cacheprovider",
            f"--junitxml={junit}", "--cov=restaurante", "--cov-report=", "--cov-fail-under=0",
        ],
        cwd=RAIZ,
        env=os.environ | entorno | {"COVERAGE_FILE": str(datos)},
    )  # fmt: skip

    if not junit.exists() or not datos.exists():
        raise SuiteNoDisponible(f"pytest terminó con código {proceso.returncode} sin resultados.")

    resultado = leer_junit(junit)
    resultado["codigo_pytest"] = proceso.returncode
    resultado["cobertura"] = cobertura_de(temporal, [datos])

    return resultado, datos


# ------------------------------------------------------------
# Veredicto e informe
# ------------------------------------------------------------


def evaluar(suites, cobertura, minimo):
    """Devuelve el veredicto y sus motivos. Una suite sin ejecutar nunca cumple."""

    motivos, incompleto = [], False

    for marcador, nombre in SUITES.items():
        suite = suites.get(marcador, {"ejecutada": False, "motivo": "no solicitada"})

        if not suite["ejecutada"]:
            incompleto = True
            motivos.append(f"{nombre}: no ejecutada ({suite['motivo']}).")
        elif suite["total"] == 0:
            motivos.append(f"{nombre}: no se ha encontrado ninguna prueba.")
        elif suite["superadas"] < suite["total"] or suite["codigo_pytest"] != 0:
            motivos.append(
                f"{nombre}: {suite['fallidas']} fallidas y {suite['omitidas']} omitidas "
                f"(pytest terminó con código {suite['codigo_pytest']})."
            )

    hay_fallos = any("no ejecutada" not in motivo for motivo in motivos)

    # Con suites sin ejecutar la cobertura es parcial y no se compara con el mínimo.
    if not incompleto and cobertura["total"] < minimo:
        hay_fallos = True
        motivos.append(f"Cobertura {cobertura['total']} % por debajo del mínimo {minimo} %.")

    if hay_fallos:
        return "NO CUMPLE", motivos

    return ("INCOMPLETO" if incompleto else "CUMPLE"), motivos


def tabla(encabezados, filas):
    lineas = [encabezados, ["---"] * len(encabezados), *filas]

    return "\n".join("| " + " | ".join(str(celda) for celda in fila) + " |" for fila in lineas)


def a_markdown(informe):
    suites = []

    for marcador, nombre in SUITES.items():
        suite = informe["suites"].get(marcador, {"ejecutada": False})

        if suite["ejecutada"]:
            suites.append(
                [
                    nombre,
                    suite["total"],
                    suite["superadas"],
                    suite["fallidas"],
                    suite["omitidas"],
                    f"{suite['cumplimiento']} %",
                    f"{suite['cobertura']['total']} %",
                ]
            )
        else:
            suites.append([nombre, "-", "-", "-", "-", "no ejecutada", "-"])

    texto = [
        "# Informe de pruebas",
        f"**Veredicto: {informe['veredicto']}**",
        f"Commit `{informe['commit']}` · {informe['fecha']} · base de datos: {informe['bd']}",
        "## Cumplimiento por suite",
        tabla(
            ["Suite", "Total", "Superadas", "Fallidas", "Omitidas", "Cumplimiento", "Cobertura"],
            suites,
        ),
    ]

    cobertura = informe["cobertura"]

    if cobertura:
        texto += [
            f"## Cobertura combinada (mínimo exigido: {informe['minimo']} %)",
            tabla(
                ["Medida", "Cobertura"],
                [
                    ["Total (líneas y ramas)", f"{cobertura['total']} %"],
                    ["Líneas", f"{cobertura['lineas']} %"],
                    ["Ramas", f"{cobertura['ramas']} %"],
                ],
            ),
            tabla(["Capa", "Cobertura"], [[c, f"{v} %"] for c, v in cobertura["capas"].items()]),
        ]

    if informe["motivos"]:
        texto += ["## Motivos", "\n".join(f"- {motivo}" for motivo in informe["motivos"])]

    fallidas = [
        nombre
        for suite in informe["suites"].values()
        for nombre in suite.get("pruebas_fallidas", [])
    ]

    if fallidas:
        texto += ["## Pruebas fallidas", "\n".join(f"- `{nombre}`" for nombre in fallidas)]

    return "\n\n".join(texto) + "\n"


def version_del_codigo():
    """Identifica el commit medido y avisa si hay cambios sin confirmar."""

    def git(*args):
        return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True).stdout

    commit = git("rev-parse", "--short", "HEAD").strip() or "desconocido"

    return commit + (" (con cambios sin confirmar)" if git("status", "--porcelain").strip() else "")


def minimo_configurado():
    with open(RAIZ / "pyproject.toml", "rb") as fichero:
        return tomllib.load(fichero)["tool"]["coverage"]["report"]["fail_under"]


# ------------------------------------------------------------
# Programa principal
# ------------------------------------------------------------


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--solo", choices=SUITES, help="ejecuta una sola suite")
    parser.add_argument(
        "--bd",
        choices=("temporal", "entorno"),
        default="temporal",
        help="base de datos de integración (por defecto, MySQL temporal en Docker)",
    )
    parser.add_argument("--salida", type=Path, default=RAIZ / "informes", help="carpeta destino")
    opciones = parser.parse_args(argv)

    # Una interrupción externa también debe eliminar el contenedor temporal.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(130))

    suites, datos = {}, []

    with tempfile.TemporaryDirectory() as carpeta:
        temporal = Path(carpeta)

        for marcador in [opciones.solo] if opciones.solo else SUITES:
            try:
                if marcador == "integration" and opciones.bd == "temporal":
                    print("\nPreparando MySQL temporal...", flush=True)

                    with mysql_temporal() as entorno:
                        suites[marcador], fichero = ejecutar_suite(marcador, temporal, entorno)
                else:
                    suites[marcador], fichero = ejecutar_suite(marcador, temporal, {})

                datos.append(fichero)
            except SuiteNoDisponible as error:
                suites[marcador] = {"ejecutada": False, "motivo": str(error)}

        cobertura = cobertura_de(temporal, datos) if datos else None

    minimo = minimo_configurado()
    veredicto, motivos = evaluar(suites, cobertura, minimo)

    informe = {
        "veredicto": veredicto,
        "motivos": motivos,
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "commit": version_del_codigo(),
        "bd": opciones.bd,
        "minimo": minimo,
        "suites": suites,
        "cobertura": cobertura,
    }
    markdown = a_markdown(informe)

    opciones.salida.mkdir(parents=True, exist_ok=True)
    (opciones.salida / "informe_pruebas.json").write_text(
        json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (opciones.salida / "informe_pruebas.md").write_text(markdown, encoding="utf-8")

    print(f"\n{markdown}\nInformes guardados en {opciones.salida}")

    return CODIGOS_SALIDA[veredicto]


if __name__ == "__main__":
    sys.exit(main())
