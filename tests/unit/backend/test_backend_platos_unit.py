import pytest

import restaurante.repositories.platos as platos_repository
from restaurante.core.exceptions import ValidationError

pytestmark = pytest.mark.unit


@pytest.mark.unit
@pytest.mark.parametrize(
    "parametros",
    [
        pytest.param({"tipo": "sopa"}, id="tipo-desconocido"),
        pytest.param({"disponible": 2}, id="disponibilidad-invalida"),
        pytest.param({"limit": 0}, id="limite-menor-que-uno"),
        pytest.param({"limit": 101}, id="limite-mayor-que-cien"),
        pytest.param({"offset": -1}, id="offset-negativo"),
    ],
)
@pytest.mark.unit
def test_ver_platos_rechaza_parametros_invalidos_sin_conectar(monkeypatch, parametros):
    def no_deberia_conectar():
        pytest.fail("La validación debe ocurrir antes de conectar con MySQL.")

    monkeypatch.setattr(platos_repository, "get_connection", no_deberia_conectar)

    with pytest.raises(ValidationError):
        platos_repository.ver_platos(**parametros)


# Simular dos consultas
def test_ver_platos_consulta_con_filtros_y_cierra_recursos(monkeypatch):
    plato = {
        "plato_id": 5,
        "nombre_plato": "Hamburguesa",
        "tipo": "principal",
        "precio": 7.5,
        "disponible": 1,
    }

    class FakeCursor:
        def __init__(self):
            self.consultas = []
            self.cerrado = False

        def execute(self, sql, parametros):
            self.consultas.append((sql, parametros))

        def fetchone(self):
            return {"total": 1}

        def fetchall(self):
            return [plato]

        def close(self):
            self.cerrado = True

    class FakeConnection:
        def __init__(self):
            self.fake_cursor = FakeCursor()
            self.cerrada = False

        def cursor(self, dictionary=False):
            assert dictionary is True
            return self.fake_cursor

        def close(self):
            self.cerrada = True

    conexion = FakeConnection()
    monkeypatch.setattr(
        platos_repository,
        "get_connection",
        lambda: conexion,
    )

    resultado = platos_repository.ver_platos(
        tipo="principal",
        disponible=1,
        limit=5,
        offset=10,
    )

    assert resultado == {
        "total": 1,
        "limit": 5,
        "offset": 10,
        "datos": [plato],
    }

    assert len(conexion.fake_cursor.consultas) == 2

    sql_total, parametros_total = conexion.fake_cursor.consultas[0]
    assert "tipo = %s" in sql_total
    assert "disponible = %s" in sql_total
    assert parametros_total == ("principal", 1)

    sql_datos, parametros_datos = conexion.fake_cursor.consultas[1]
    assert "ORDER BY plato_id LIMIT %s OFFSET %s" in sql_datos
    assert parametros_datos == ("principal", 1, 5, 10)

    assert conexion.fake_cursor.cerrado is True
    assert conexion.cerrada is True
