import pytest

from restaurante.repositories.platos import ver_platos

pytestmark = pytest.mark.integration


# Pruebas de solo lectura
def test_ver_platos_consulta_mysql():
    resultado = ver_platos()

    assert resultado["total"] >= len(resultado["datos"])
    assert resultado["limit"] == 10
    assert resultado["offset"] == 0
    assert isinstance(resultado["datos"], list)

    for plato in resultado["datos"]:
        assert {
            "plato_id",
            "nombre_plato",
            "tipo",
            "precio",
            "disponible",
        } <= plato.keys()


# Pruebas de solo lectura
def test_ver_platos_filtra_por_tipo_en_mysql():
    resultado = ver_platos(tipo="principal", limit=100)

    assert all(plato["tipo"] == "principal" for plato in resultado["datos"])
    assert resultado["total"] >= len(resultado["datos"])
