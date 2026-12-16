"""Pruebas de consultas y gestión de errores en repositorios administrativos."""

import mysql.connector
import pytest

import restaurante.repositories.clientes as clientes_repo
import restaurante.repositories.empleados as empleados_repo
import restaurante.repositories.usuarios as usuarios_repo
from restaurante.core.exceptions import ConflictError, DatabaseError, NotFoundError

pytestmark = pytest.mark.unit


class FakeCursor:
    def __init__(self, one_rows=(), all_rows=(), fail_on_execute=False):
        self.one_rows = iter(one_rows)
        self.all_rows = list(all_rows)
        self.fail_on_execute = fail_on_execute
        self.executed = []
        self.closed = False
        self.lastrowid = 70

    def execute(self, sql, params=None):
        self.executed.append((sql, params))
        if "INSERT INTO clientes" in sql or "INSERT INTO empleados" in sql:
            self.lastrowid = 70
        if self.fail_on_execute:
            raise mysql.connector.Error("simulated database failure")

    def fetchone(self):
        return next(self.one_rows)

    def fetchall(self):
        return self.all_rows

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, cursor):
        self.cursor_instance = cursor
        self.closed = False
        self.started = 0
        self.commits = 0
        self.rollbacks = 0

    def cursor(self, **kwargs):
        assert kwargs == {"dictionary": True}
        return self.cursor_instance

    def close(self):
        self.closed = True

    def start_transaction(self):
        self.started += 1

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


def install_db(monkeypatch, repository, cursor):
    connection = FakeConnection(cursor)
    monkeypatch.setattr(repository, "get_connection", lambda: connection)
    return connection


def test_list_customers_combines_filters_and_paginates(monkeypatch):
    row = {
        "cliente_id": 4,
        "nombre": "Ana",
        "apellido": "Pérez",
        "telefono": None,
        "email": "ana@example.com",
    }
    cursor = FakeCursor(one_rows=[{"total": 1}], all_rows=[row])
    connection = install_db(monkeypatch, clientes_repo, cursor)

    result = clientes_repo.ver_clientes(" Ana ", "Pérez", limit=5, offset=10)

    assert result == {"total": 1, "limit": 5, "offset": 10, "datos": [row]}
    assert cursor.executed[0][1] == ("%Ana%", "%Pérez%")
    assert cursor.executed[1][1] == ("%Ana%", "%Pérez%", 5, 10)
    assert "password_hash" not in cursor.executed[1][0]
    assert cursor.closed and connection.closed


def test_get_customer_returns_not_found_and_closes_resources(monkeypatch):
    cursor = FakeCursor(one_rows=[None])
    connection = install_db(monkeypatch, clientes_repo, cursor)

    with pytest.raises(NotFoundError):
        clientes_repo.ver_cliente(22)

    assert cursor.executed[0][1] == (22,)
    assert cursor.closed and connection.closed


def test_list_employees_filters_role_and_returns_rows(monkeypatch):
    row = {
        "empleado_id": 3,
        "nombre": "Luis",
        "apellido": "Díaz",
        "telefono": "600000000",
        "email": "luis@example.com",
        "rol": "admin",
    }
    cursor = FakeCursor(one_rows=[{"total": 1}], all_rows=[row])
    connection = install_db(monkeypatch, empleados_repo, cursor)

    result = empleados_repo.ver_empleados("Luis", rol="admin", limit=3, offset=2)

    assert result["datos"] == [row]
    assert result["total"] == 1
    assert cursor.executed[0][1] == ("%Luis%", "admin")
    assert cursor.executed[1][1] == ("%Luis%", "admin", 3, 2)
    assert cursor.closed and connection.closed


def test_get_employee_returns_not_found_and_closes_resources(monkeypatch):
    cursor = FakeCursor(one_rows=[None])
    connection = install_db(monkeypatch, empleados_repo, cursor)

    with pytest.raises(NotFoundError):
        empleados_repo.ver_empleado(12)

    assert cursor.closed and connection.closed


def test_list_users_filters_email_and_role(monkeypatch):
    row = {
        "usuario_id": 9,
        "email": "admin@example.com",
        "rol": "admin",
        "cliente_id": None,
        "empleado_id": 3,
    }
    cursor = FakeCursor(one_rows=[{"total": 1}], all_rows=[row])
    connection = install_db(monkeypatch, usuarios_repo, cursor)

    result = usuarios_repo.ver_usuarios(" ADMIN@ ", "admin", limit=2, offset=4)

    assert result["datos"] == [row]
    assert cursor.executed[0][1] == ("%admin@%", "admin")
    assert cursor.executed[1][1] == ("%admin@%", "admin", 2, 4)
    assert "password_hash" not in cursor.executed[1][0]
    assert cursor.closed and connection.closed


def test_get_user_returns_not_found_and_closes_resources(monkeypatch):
    cursor = FakeCursor(one_rows=[None])
    connection = install_db(monkeypatch, usuarios_repo, cursor)

    with pytest.raises(NotFoundError):
        usuarios_repo.ver_usuario(17)

    assert cursor.closed and connection.closed


def test_list_roles_returns_rows_and_closes_resources(monkeypatch):
    roles = [
        {"rol_id": 1, "rol": "cliente"},
        {"rol_id": 2, "rol": "empleado"},
        {"rol_id": 3, "rol": "admin"},
    ]
    cursor = FakeCursor(all_rows=roles)
    connection = install_db(monkeypatch, usuarios_repo, cursor)

    assert usuarios_repo.ver_roles() == roles
    assert len(cursor.executed) == 1
    assert cursor.closed and connection.closed


def test_database_errors_are_translated_and_resources_are_closed(monkeypatch):
    cursor = FakeCursor(fail_on_execute=True)
    connection = install_db(monkeypatch, clientes_repo, cursor)

    with pytest.raises(DatabaseError):
        clientes_repo.ver_clientes()

    assert cursor.closed and connection.closed


def test_register_customer_creates_account_atomically(monkeypatch):
    cursor = FakeCursor(one_rows=[{"rol_id": 1}, None])
    connection = install_db(monkeypatch, clientes_repo, cursor)
    monkeypatch.setattr(clientes_repo, "hash_password", lambda password: f"hash:{password}")

    result = clientes_repo.registrar_cliente(
        " Ana ", " Pérez ", " ANA@EXAMPLE.COM ", "password-larga-de-prueba", "  "
    )

    assert result == {
        "cliente_id": 70,
        "nombre": "Ana",
        "apellido": "Pérez",
        "telefono": None,
        "email": "ana@example.com",
    }
    assert connection.started == 1
    assert connection.commits == 1 and connection.rollbacks == 0
    assert cursor.executed[1][1] == ("ana@example.com",)
    assert cursor.executed[3][1] == (
        "ana@example.com",
        "hash:password-larga-de-prueba",
        1,
        70,
    )
    assert "password" not in result
    assert cursor.closed and connection.closed


def test_register_customer_duplicate_email_rolls_back(monkeypatch):
    cursor = FakeCursor(one_rows=[{"rol_id": 1}, {"usuario_id": 8}])
    connection = install_db(monkeypatch, clientes_repo, cursor)
    monkeypatch.setattr(clientes_repo, "hash_password", lambda _: "hashed")

    with pytest.raises(ConflictError):
        clientes_repo.registrar_cliente(
            "Ana", "Pérez", "ana@example.com", "password-larga-de-prueba"
        )

    assert connection.commits == 0 and connection.rollbacks == 1
    assert cursor.closed and connection.closed


def test_register_employee_creates_admin_account_atomically(monkeypatch):
    cursor = FakeCursor(one_rows=[{"rol_id": 3}, None])
    connection = install_db(monkeypatch, empleados_repo, cursor)
    monkeypatch.setattr(empleados_repo, "hash_password", lambda password: f"hash:{password}")

    result = empleados_repo.registrar_empleado(
        " Luis ", " Díaz ", " LUIS@EXAMPLE.COM ", "password-larga-de-prueba", rol="admin"
    )

    assert result == {
        "empleado_id": 70,
        "nombre": "Luis",
        "apellido": "Díaz",
        "telefono": None,
        "email": "luis@example.com",
        "rol": "admin",
    }
    assert cursor.executed[0][1] == ("admin",)
    assert cursor.executed[1][1] == ("luis@example.com",)
    assert cursor.executed[3][1] == (
        "luis@example.com",
        "hash:password-larga-de-prueba",
        3,
        70,
    )
    assert connection.commits == 1 and connection.rollbacks == 0
    assert cursor.closed and connection.closed


def test_register_employee_duplicate_email_rolls_back(monkeypatch):
    cursor = FakeCursor(one_rows=[{"rol_id": 2}, {"usuario_id": 5}])
    connection = install_db(monkeypatch, empleados_repo, cursor)
    monkeypatch.setattr(empleados_repo, "hash_password", lambda _: "hashed")

    with pytest.raises(ConflictError):
        empleados_repo.registrar_empleado(
            "Luis", "Díaz", "luis@example.com", "password-larga-de-prueba"
        )

    assert connection.commits == 0 and connection.rollbacks == 1
    assert cursor.closed and connection.closed


def test_update_customer_changes_profile_and_email_atomically(monkeypatch):
    customer = {
        "cliente_id": 7,
        "nombre": "Ana",
        "apellido": "Pérez",
        "telefono": None,
        "email": "ana.nueva@example.com",
    }
    cursor = FakeCursor(
        one_rows=[{"cliente_id": 7, "usuario_id": 12, "email": "ana@example.com"}, customer]
    )
    connection = install_db(monkeypatch, clientes_repo, cursor)

    result = clientes_repo.actualizar_cliente(
        7, nombre=" Ana ", telefono="", email=" ANA.NUEVA@EXAMPLE.COM "
    )

    assert result == customer
    assert cursor.executed[1][1] == ("Ana", None, 7)
    assert cursor.executed[2][1] == ("ana.nueva@example.com", 12)
    assert connection.commits == 1 and connection.rollbacks == 0
    assert cursor.closed and connection.closed


def test_update_employee_not_found_rolls_back(monkeypatch):
    cursor = FakeCursor(one_rows=[None])
    connection = install_db(monkeypatch, empleados_repo, cursor)

    with pytest.raises(NotFoundError):
        empleados_repo.actualizar_empleado(7, nombre="Luis")

    assert connection.commits == 0 and connection.rollbacks == 1
    assert cursor.closed and connection.closed


def test_delete_customer_without_orders_removes_account_and_profile(monkeypatch):
    customer = {
        "cliente_id": 7,
        "nombre": "Ana",
        "apellido": "Pérez",
        "telefono": None,
        "usuario_id": 12,
        "email": "ana@example.com",
    }
    cursor = FakeCursor(one_rows=[customer, None])
    connection = install_db(monkeypatch, clientes_repo, cursor)

    result = clientes_repo.eliminar_cliente(7)

    assert result == {
        "cliente_id": 7,
        "nombre": "Ana",
        "apellido": "Pérez",
        "telefono": None,
        "email": "ana@example.com",
    }
    delete_sql = [sql for sql, _ in cursor.executed if "DELETE FROM" in sql]
    assert len(delete_sql) == 2
    assert "usuarios" in delete_sql[0]
    assert "clientes" in delete_sql[1]
    assert connection.commits == 1 and connection.rollbacks == 0
    assert cursor.closed and connection.closed


def test_delete_customer_with_orders_rolls_back(monkeypatch):
    customer = {
        "cliente_id": 7,
        "nombre": "Ana",
        "apellido": "Pérez",
        "telefono": None,
        "usuario_id": 12,
        "email": "ana@example.com",
    }
    cursor = FakeCursor(one_rows=[customer, {"pedido_id": 33}])
    connection = install_db(monkeypatch, clientes_repo, cursor)

    with pytest.raises(ConflictError):
        clientes_repo.eliminar_cliente(7)

    assert not any("DELETE FROM" in sql for sql, _ in cursor.executed)
    assert connection.commits == 0 and connection.rollbacks == 1
    assert cursor.closed and connection.closed


def test_delete_employee_preserves_last_admin(monkeypatch):
    employee = {
        "empleado_id": 5,
        "nombre": "Admin",
        "apellido": "Uno",
        "telefono": None,
        "usuario_id": 17,
        "email": "admin@example.com",
        "rol": "admin",
    }
    cursor = FakeCursor(
        one_rows=[{"rol_id": 3}, employee, None, None]
    )
    connection = install_db(monkeypatch, empleados_repo, cursor)

    with pytest.raises(ConflictError, match="último administrador"):
        empleados_repo.eliminar_empleado(5)

    assert not any("DELETE FROM" in sql for sql, _ in cursor.executed)
    assert connection.commits == 0 and connection.rollbacks == 1
    assert cursor.closed and connection.closed
