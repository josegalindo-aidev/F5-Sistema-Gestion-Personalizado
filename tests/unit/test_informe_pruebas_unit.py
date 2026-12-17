"""El informe de pruebas no puede declarar cumplimiento sin haberlo comprobado."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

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
    "codigo": 0,
}
TODAS = {"unit": CORRECTA, "integration": CORRECTA, "javascript": CORRECTA}
SIN_EJECUTAR = {"ejecutada": False, "motivo": "sin Docker"}


@pytest.mark.parametrize(
    ("suites", "total", "veredicto"),
    [
        (TODAS, 95.0, "CUMPLE"),
        (TODAS, 89.9, "NO CUMPLE"),
        ({"unit": CORRECTA}, 95.0, "INCOMPLETO"),
        (TODAS | {"javascript": SIN_EJECUTAR}, 95.0, "INCOMPLETO"),
        (TODAS | {"integration": SIN_EJECUTAR}, 95.0, "INCOMPLETO"),
        (TODAS | {"unit": CORRECTA | {"superadas": 2, "fallidas": 1}}, 95.0, "NO CUMPLE"),
        (TODAS | {"unit": CORRECTA | {"superadas": 2, "omitidas": 1}}, 95.0, "NO CUMPLE"),
        (TODAS | {"unit": CORRECTA | {"codigo": 1}}, 95.0, "NO CUMPLE"),
        (TODAS | {"unit": CORRECTA | {"total": 0, "superadas": 0}}, 95.0, "NO CUMPLE"),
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


def test_javascript_uses_local_node(monkeypatch):
    monkeypatch.setattr(informe, "node_local", lambda: True)

    assert informe.orden_node(["a.test.cjs"]) == [
        "node",
        "--test",
        "--test-reporter=junit",
        "a.test.cjs",
    ]


def test_javascript_falls_back_to_docker_without_network(monkeypatch):
    monkeypatch.setattr(informe, "node_local", lambda: False)
    monkeypatch.setattr(informe.shutil, "which", lambda _: "docker")
    monkeypatch.setattr(informe, "docker", lambda *_: SimpleNamespace(returncode=0))

    orden = informe.orden_node(["a.test.cjs"])

    assert orden[:5] == ["docker", "run", "--rm", "--network", "none"]
    assert informe.IMAGEN_NODE in orden


def test_javascript_without_node_or_docker_is_not_run(monkeypatch):
    monkeypatch.setattr(informe, "node_local", lambda: False)
    monkeypatch.setattr(informe.shutil, "which", lambda _: None)

    with pytest.raises(informe.SuiteNoDisponible):
        informe.orden_node(["a.test.cjs"])


@pytest.mark.parametrize(("version", "valida"), [("v22.3.0", True), ("v18.20.0", False)])
def test_local_node_needs_a_recent_version(monkeypatch, version, valida):
    monkeypatch.setattr(informe.shutil, "which", lambda _: "node")
    monkeypatch.setattr(informe.subprocess, "run", lambda *_, **__: SimpleNamespace(stdout=version))

    assert informe.node_local() is valida


@pytest.mark.parametrize(
    ("salida", "codigo", "superadas"),
    [
        ('<testsuites><testcase classname="test" name="ok"/></testsuites>', 0, 1),
        (
            '<testsuites><testcase classname="test" name="mal"><failure/></testcase></testsuites>',
            1,
            0,
        ),
    ],
)
def test_javascript_results_are_read_from_junit(monkeypatch, tmp_path, salida, codigo, superadas):
    monkeypatch.setattr(informe, "orden_node", lambda _: ["node"])
    monkeypatch.setattr(
        informe.subprocess,
        "run",
        lambda *_, **__: SimpleNamespace(stdout=salida, returncode=codigo),
    )

    resultado = informe.ejecutar_javascript(tmp_path)

    assert (resultado["total"], resultado["superadas"], resultado["codigo"]) == (
        1,
        superadas,
        codigo,
    )


def test_javascript_without_readable_output_is_not_run(monkeypatch, tmp_path):
    monkeypatch.setattr(informe, "orden_node", lambda _: ["node"])
    monkeypatch.setattr(
        informe.subprocess, "run", lambda *_, **__: SimpleNamespace(stdout="", returncode=125)
    )

    with pytest.raises(informe.SuiteNoDisponible):
        informe.ejecutar_javascript(tmp_path)
