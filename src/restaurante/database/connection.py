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
# - Si todas están en uso, se espera un tiempo limitado.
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


import time

import mysql.connector

from restaurante.core.config import settings

# ============================================================
# CONFIGURACIÓN DEL POOL
# ============================================================

POOL_NAME = "restaurante_pool"
POOL_SIZE = 5
# Tiempo máximo de espera cuando todas las conexiones están en uso.
POOL_WAIT_SECONDS = 10
POOL_RETRY_SECONDS = 0.05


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
        - Con el pool agotado, reintenta hasta POOL_WAIT_SECONDS.

    EXCEPCIONES:
        mysql.connector.Error:
            Error de conexión con MySQL.

        mysql.connector.errors.PoolError:
            No se ha liberado ninguna conexión en el plazo.
    """

    limite = time.monotonic() + POOL_WAIT_SECONDS

    # mysql-connector no espera: falla en cuanto el pool está vacío.
    while True:
        try:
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
        except mysql.connector.errors.PoolError as e:
            # Otros errores del pool no se resuelven esperando.
            if "pool exhausted" not in str(e) or time.monotonic() >= limite:
                raise

            time.sleep(POOL_RETRY_SECONDS)
