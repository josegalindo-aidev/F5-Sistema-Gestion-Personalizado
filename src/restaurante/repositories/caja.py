from datetime import date

import mysql.connector

from restaurante.core.exceptions import DatabaseError, ValidationError
from restaurante.database.connection import get_connection

# ============================================================
# MÓDULO 08 — CIERRE DE CAJA
# ============================================================
#
# OBJETIVO:
# Obtener un resumen de los ingresos diarios
# del restaurante.
#
# REGLAS GENERALES:
# - El cierre de caja utiliza los pagos registrados.
# - Los ingresos se contabilizan según fecha_pago.
# - Se distinguen los pagos en efectivo y tarjeta.
# - Se incluyen todos los pagos del día,
#   independientemente de la finalización del pedido.
# - No se contemplan costes, gastos ni beneficios.
# - No se modifica ningún dato de la base de datos.
# - No se almacena un cierre de caja independiente.
# - El acceso está reservado a administradores.
#
# ============================================================


# ------------------------------------------------------------
# 08.01 — CONSULTA DEL CIERRE DE CAJA DIARIO
# ------------------------------------------------------------


def cierre_caja(fecha=None):
    """
    Obtiene un resumen de los ingresos del restaurante
    correspondientes a una fecha determinada.

    PARÁMETROS:
        fecha (str): fecha en formato YYYY-MM-DD.
            Si es None, se utiliza la fecha actual
            del servidor MySQL.

    RETORNO:
        dict:
            - fecha
            - total_ingresos
            - total_efectivo
            - total_tarjeta
            - total_pagos
            - pagos_efectivo
            - pagos_tarjeta

    REGLAS DE NEGOCIO:
        - Los ingresos se calculan a partir de pagos.
        - Se utiliza fecha_pago, no la fecha del pedido.
        - Se incluyen todos los pagos del día solicitado.
        - Si no existen pagos, se devuelven importes
          y cantidades iguales a cero.
        - No se modifican los registros históricos.
        - No se contemplan gastos ni beneficios.
        - El cierre es una consulta estadística,
          no un bloqueo contable definitivo.

    EXCEPCIONES:
        ValidationError: fecha no válida.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /caja/cierre.
        Código HTTP recomendado: 200.

    SEGURIDAD:
        Acceso reservado a administradores.

        La autorización deberá comprobarse desde la API.
    """

    # 1. Validar la fecha recibida.

    fecha_validada = None

    if fecha is not None:
        if not isinstance(fecha, str):
            raise ValidationError("La fecha debe tener el formato YYYY-MM-DD.")

        try:
            fecha_validada = date.fromisoformat(fecha)

            if fecha_validada.isoformat() != fecha:
                raise ValueError

        except ValueError as e:
            raise ValidationError("La fecha debe ser válida y tener el formato YYYY-MM-DD.") from e

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 4. Obtener la fecha actual de MySQL
        # si no se ha proporcionado una fecha.

        if fecha_validada is None:
            cursor.execute("SELECT CURRENT_DATE AS fecha")

            fecha_validada = cursor.fetchone()["fecha"]

        # 5. Calcular los ingresos y el número de pagos.
        #
        # COALESCE evita devolver NULL cuando no
        # existen pagos en la fecha solicitada.
        #
        # CASE WHEN permite realizar agregaciones
        # condicionadas por método de pago.

        sql = """
            SELECT

                COALESCE(
                    SUM(importe),
                    0.00
                ) AS total_ingresos,

                COALESCE(
                    SUM(
                        CASE
                            WHEN metodo_pago = 'efectivo'
                            THEN importe
                            ELSE 0.00
                        END
                    ),
                    0.00
                ) AS total_efectivo,

                COALESCE(
                    SUM(
                        CASE
                            WHEN metodo_pago = 'tarjeta'
                            THEN importe
                            ELSE 0.00
                        END
                    ),
                    0.00
                ) AS total_tarjeta,

                COUNT(*) AS total_pagos,

                COUNT(
                    CASE
                        WHEN metodo_pago = 'efectivo'
                        THEN 1
                    END
                ) AS pagos_efectivo,

                COUNT(
                    CASE
                        WHEN metodo_pago = 'tarjeta'
                        THEN 1
                    END
                ) AS pagos_tarjeta

            FROM pagos

            WHERE DATE(fecha_pago) = %s
        """

        cursor.execute(sql, (fecha_validada,))

        resumen = cursor.fetchone()

        # 6. Incorporar la fecha al resultado.

        return {"fecha": fecha_validada.isoformat(), **resumen}

    except mysql.connector.Error as e:
        # 7. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se ha podido consultar el cierre de caja.") from e

    finally:
        # 8. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()
