"""El informe de pruebas no puede declarar cumplimiento sin haberlo comprobado."""

import importlib.util
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

RUTA = Path(__file__).resolve().parents[2] / "scripts" / "informe_pruebas.py"
spec = importlib.util.spec_from_file_location("informe_pruebas", RUTA)
informe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(informe)

CORRECTA = {
    "ejecutada": True,
    "total": 3,
    "superadas": 3,
    "fallidas": 0,
    "omitidas": 0,
    "codigo_pytest": 0,
}
AMBAS = {"unit": CORRECTA, "integration": CORRECTA}
SIN_EJECUTAR = {"ejecutada": False, "motivo": "sin Docker"}


@pytest.mark.parametrize(
    ("suites", "total", "veredicto"),
    [
        (AMBAS, 95.0, "CUMPLE"),
        (AMBAS, 89.9, "NO CUMPLE"),
        ({"unit": CORRECTA}, 95.0, "INCOMPLETO"),
        ({"unit": CORRECTA, "integration": SIN_EJECUTAR}, 95.0, "INCOMPLETO"),
        (AMBAS | {"unit": CORRECTA | {"superadas": 2, "fallidas": 1}}, 95.0, "NO CUMPLE"),
        (AMBAS | {"unit": CORRECTA | {"superadas": 2, "omitidas": 1}}, 95.0, "NO CUMPLE"),
        (AMBAS | {"unit": CORRECTA | {"codigo_pytest": 1}}, 95.0, "NO CUMPLE"),
        (AMBAS | {"unit": CORRECTA | {"total": 0, "superadas": 0}}, 95.0, "NO CUMPLE"),
    ],
)
def test_verdict(suites, total, veredicto):
    assert informe.evaluar(suites, {"total": total}, 90)[0] == veredicto


def test_junit_counts_failures_errors_and_skips(tmp_path):
    ruta = tmp_path / "junit.xml"
    ruta.write_text(
        "<testsuites><testsuite>"
        '<testcase classname="a" name="ok" time="0.1"/>'
        '<testcase classname="a" name="falla"><failure/></testcase>'
        '<testcase classname="a" name="error"><error/></testcase>'
        '<testcase classname="a" name="omitida"><skipped/></testcase>'
        "</testsuite></testsuites>",
        encoding="utf-8",
    )

    resultado = informe.leer_junit(ruta)

    assert (resultado["superadas"], resultado["fallidas"], resultado["omitidas"]) == (1, 2, 1)
    assert resultado["cumplimiento"] == 25.0
    assert resultado["pruebas_fallidas"] == ["a::falla", "a::error"]
