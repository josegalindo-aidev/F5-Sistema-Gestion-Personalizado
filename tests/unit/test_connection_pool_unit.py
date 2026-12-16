"""Con el pool agotado se espera una conexión libre durante un tiempo limitado."""

from unittest.mock import Mock

import mysql.connector
import pytest

import restaurante.database.connection as connection

pytestmark = pytest.mark.unit

AGOTADO = mysql.connector.errors.PoolError("Failed getting connection; pool exhausted")


class Reloj:
    def __init__(self):
        self.ahora = 0.0

    def monotonic(self):
        return self.ahora

    def sleep(self, segundos):
        self.ahora += segundos


@pytest.fixture
def reloj(monkeypatch):
    falso = Reloj()
    monkeypatch.setattr(connection, "time", falso)

    return falso


def preparar(monkeypatch, **opciones):
    connect = Mock(**opciones)
    monkeypatch.setattr(connection.mysql.connector, "connect", connect)

    return connect


def test_waits_until_a_connection_is_released(monkeypatch, reloj):
    libre = object()
    connect = preparar(monkeypatch, side_effect=[AGOTADO, AGOTADO, libre])

    assert connection.get_connection() is libre
    assert connect.call_count == 3


def test_gives_up_when_the_wait_limit_is_reached(monkeypatch, reloj):
    preparar(monkeypatch, side_effect=AGOTADO)

    with pytest.raises(mysql.connector.errors.PoolError):
        connection.get_connection()

    assert reloj.ahora == pytest.approx(
        connection.POOL_WAIT_SECONDS, abs=2 * connection.POOL_RETRY_SECONDS
    )


@pytest.mark.parametrize(
    "error",
    [
        mysql.connector.errors.PoolError("Pool size should be higher than 0"),
        mysql.connector.Error(msg="Access denied", errno=1045),
    ],
    ids=["otro-error-de-pool", "error-de-mysql"],
)
def test_other_errors_are_raised_without_retrying(monkeypatch, reloj, error):
    connect = preparar(monkeypatch, side_effect=error)

    with pytest.raises(type(error)):
        connection.get_connection()

    assert connect.call_count == 1
