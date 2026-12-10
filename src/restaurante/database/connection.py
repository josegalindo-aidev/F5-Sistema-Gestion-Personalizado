# ============================================================
# connection.py — Gestión del pool de conexiones
# ============================================================
#
# OBJETIVO:
# Centralizar el acceso a la base de datos MySQL mediante
# un pool de conexiones reutilizables.
#
# RESPONSABILIDADES:
# - Obtener la configuración de conexión.
# - Crear y reutilizar el pool de conexiones.
# - Proporcionar conexiones a los módulos del Backend.
# - Propagar los errores al módulo que utiliza la conexión.
#
# REGLAS:
# - Todos los módulos deben utilizar get_connection().
# - Cada conexión debe devolverse después de utilizarla.
# - conexion.close() devuelve la conexión al pool.
# - Cada operación debe gestionar sus propios cursores
#   y transacciones.
# - No se implementan consultas SQL en este módulo.
# - No se implementan operaciones CRUD.
#
# COMPATIBILIDAD:
# Se mantiene la interfaz original de get_connection()
# para evitar modificaciones en los repositories.
#
# ============================================================


import mysql.connector

from restaurante.core.config import settings


# ============================================================
# CONFIGURACIÓN DEL POOL
# ============================================================

POOL_NAME = "restaurante_pool"
POOL_SIZE = 5


# ============================================================
# OBTENCIÓN DE UNA CONEXIÓN
# ============================================================


def get_connection():
    """
    Obtiene una conexión del pool de conexiones MySQL.

    RETORNO:
        PooledMySQLConnection: conexión disponible.

    FUNCIONAMIENTO:
        - En la primera llamada se crea el pool.
        - En las siguientes llamadas se reutiliza el pool.
        - close() devuelve la conexión al pool.

    EXCEPCIONES:
        mysql.connector.Error:
            Error de conexión con MySQL.

        mysql.connector.errors.PoolError:
            No hay conexiones disponibles en el pool.
    """

    return mysql.connector.connect(
        pool_name=POOL_NAME,
        pool_size=POOL_SIZE,
        pool_reset_session=True,
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
    )
