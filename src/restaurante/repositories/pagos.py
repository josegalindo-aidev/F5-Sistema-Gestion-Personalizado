from datetime import date

import mysql.connector

from restaurante.core.exceptions import ConflictError, DatabaseError, NotFoundError, ValidationError
from restaurante.database.cleanup import limpiar_sin_interrumpir
from restaurante.database.connection import get_connection

# ============================================================
# MÓDULO 07 — GESTIÓN DE PAGOS
# ============================================================
#
# OBJETIVO:
# Gestionar los pagos asociados a los pedidos
# realizados en el restaurante.
#
# REGLAS GENERALES:
# - Cada pedido admite un único pago.
# - El pago debe cubrir el importe total del pedido.
# - Métodos de pago: efectivo y tarjeta.
# - No se permiten pagos parciales.
# - No se permite modificar ni eliminar pagos.
# - No se contempla la devolución de pagos.
# - El registro del pago confirma el pedido.
# - Los pagos forman parte del historial económico.
# - Las consultas económicas utilizan fecha_pago.
# - No se integra una pasarela de pago real
#   en la versión actual.
#
# ============================================================


# ------------------------------------------------------------
# 07.01 — CONSULTA GENERAL DE PAGOS
# ------------------------------------------------------------


def ver_pagos(
    pedido_id=None,
    cliente_id=None,
    metodo_pago=None,
    fecha_desde=None,
    fecha_hasta=None,
    limit=10,
    offset=0,
):
    """
    Consulta los pagos registrados en el restaurante.

    PARÁMETROS:
        pedido_id (int): filtro opcional por pedido.

        cliente_id (int): filtro opcional por cliente.

        metodo_pago (str): filtro opcional por método.
            Valores permitidos: efectivo, tarjeta.

        fecha_desde (str): fecha inicial incluida.
            Formato YYYY-MM-DD.

        fecha_hasta (str): fecha final incluida.
            Formato YYYY-MM-DD.

        limit (int): número máximo de registros.
            Entre 1 y 100.

        offset (int): número de registros a omitir.
            Mayor o igual que cero.

    RETORNO:
        dict:
            - total
            - limit
            - offset
            - datos

        Cada pago contiene:
            - pago_id
            - pedido_id
            - cliente_id
            - importe
            - metodo_pago
            - fecha_pago

    REGLAS DE NEGOCIO:
        - Los filtros pueden combinarse.
        - Los filtros temporales utilizan fecha_pago.
        - La fecha inicial no puede ser posterior
          a la fecha final.
        - Se permite utilizar un único límite temporal.
        - La ausencia de resultados devuelve una lista vacía.
        - Los pagos más recientes aparecen primero.
        - La consulta no modifica ningún dato.

    EXCEPCIONES:
        ValidationError: parámetros no válidos.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /pagos.
        Código HTTP recomendado: 200.

    SEGURIDAD:
        El cliente solo podrá consultar sus propios pagos.

        El administrador podrá consultar todos los pagos.

        La autorización deberá comprobarse desde la API.
    """

    # 1. Validar los parámetros de paginación.

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValidationError("El límite debe estar entre 1 y 100.")

    if type(offset) is not int or offset < 0:
        raise ValidationError("El desplazamiento no puede ser negativo.")

    # 2. Preparar las condiciones de filtrado.

    condiciones = []
    parametros = []

    # 3. Validar los identificadores opcionales.

    for campo, valor in (("pedido_id", pedido_id), ("cliente_id", cliente_id)):
        if valor is not None:
            if type(valor) is not int or valor <= 0:
                raise ValidationError(f"El campo {campo} no es válido.")

            condiciones.append(f"p.{campo} = %s")
            parametros.append(valor)

    # 4. Validar el método de pago.

    if metodo_pago is not None:
        if metodo_pago not in ("efectivo", "tarjeta"):
            raise ValidationError("El método de pago debe ser efectivo o tarjeta.")

        condiciones.append("pg.metodo_pago = %s")
        parametros.append(metodo_pago)

    # 5. Validar las fechas recibidas.

    fechas = {}

    for campo, valor in (("fecha_desde", fecha_desde), ("fecha_hasta", fecha_hasta)):
        if valor is not None:
            if not isinstance(valor, str):
                raise ValidationError(f"{campo} debe tener el formato YYYY-MM-DD.")

            try:
                fecha_validada = date.fromisoformat(valor)

                if fecha_validada.isoformat() != valor:
                    raise ValueError

            except ValueError as e:
                raise ValidationError(
                    f"{campo} debe ser una fecha válida con formato YYYY-MM-DD."
                ) from e

            fechas[campo] = fecha_validada

    # 6. Comprobar la coherencia del intervalo temporal.

    if fecha_desde is not None and fecha_hasta is not None:
        if fechas["fecha_desde"] > fechas["fecha_hasta"]:
            raise ValidationError("La fecha inicial no puede ser posterior a la fecha final.")

    # 7. Incorporar los filtros temporales.

    if fecha_desde is not None:
        condiciones.append("DATE(pg.fecha_pago) >= %s")
        parametros.append(fechas["fecha_desde"])

    if fecha_hasta is not None:
        condiciones.append("DATE(pg.fecha_pago) <= %s")
        parametros.append(fechas["fecha_hasta"])

    # 8. Construir la relación entre pagos y pedidos.

    relacion = """
        FROM pagos pg
        JOIN pedidos p
            ON pg.pedido_id = p.pedido_id
    """

    where = " WHERE " + " AND ".join(condiciones) if condiciones else ""

    # 9. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 10. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 11. Obtener el total de registros filtrados.

        sql_total = "SELECT COUNT(*) AS total " + relacion + where

        cursor.execute(sql_total, tuple(parametros))

        total = cursor.fetchone()["total"]

        # 12. Consultar los pagos.

        sql = """
            SELECT
                pg.pago_id,
                pg.pedido_id,
                p.cliente_id,
                pg.importe,
                pg.metodo_pago,
                pg.fecha_pago
        """

        sql += relacion + where

        sql += """
            ORDER BY pg.fecha_pago DESC, pg.pago_id DESC
            LIMIT %s OFFSET %s
        """

        cursor.execute(sql, tuple(parametros + [limit, offset]))

        pagos = cursor.fetchall()

        # 13. Devolver los datos y la paginación.

        return {"total": total, "limit": limit, "offset": offset, "datos": pagos}

    except mysql.connector.Error as e:
        # 14. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se han podido consultar los pagos.") from e

    finally:
        # 15. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 07.02 — CONSULTA INDIVIDUAL DE UN PAGO
# ------------------------------------------------------------


def ver_pago(pago_id):
    """
    Consulta un pago específico mediante su clave primaria.

    PARÁMETROS:
        pago_id (int): identificador único del pago.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos del pago.
            - pago_id
            - pedido_id
            - cliente_id
            - importe
            - metodo_pago
            - fecha_pago

    REGLAS DE NEGOCIO:
        - Cada pago pertenece a un único pedido.
        - Cada pedido admite como máximo un pago.
        - El pago forma parte del historial económico.
        - La consulta no modifica ningún dato.
        - Se mantiene la misma estructura de datos que
          en ver_pagos(), sin información de paginación.

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: pago no encontrado.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /pagos/{pago_id}.
        Código HTTP recomendado en caso de éxito: 200.

    SEGURIDAD:
        El cliente solo podrá consultar sus propios pagos.

        El administrador podrá consultar todos los pagos.

        La autorización deberá comprobarse desde la API.
    """

    # 1. Validar el identificador recibido.

    if type(pago_id) is not int or pago_id <= 0:
        raise ValidationError("Identificador de pago no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 4. Consultar el pago y su cliente asociado.

        sql = """
            SELECT
                pg.pago_id,
                pg.pedido_id,
                p.cliente_id,
                pg.importe,
                pg.metodo_pago,
                pg.fecha_pago
            FROM pagos pg
            JOIN pedidos p
                ON pg.pedido_id = p.pedido_id
            WHERE pg.pago_id = %s
        """

        cursor.execute(sql, (pago_id,))

        # 5. Recuperar un único registro.

        pago = cursor.fetchone()

        # 6. Comprobar si existe el pago.

        if pago is None:
            raise NotFoundError("Pago no encontrado.")

        # 7. Devolver los datos del pago.

        return pago

    except mysql.connector.Error as e:
        # 8. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se ha podido consultar el pago.") from e

    finally:
        # 9. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 07.03 — REGISTRO DE UN PAGO
# ------------------------------------------------------------


def registrar_pago(pedido_id, metodo_pago):
    """
    Registra el pago completo de un pedido pendiente
    y cambia su estado a confirmado.

    PARÁMETROS:
        pedido_id (int): identificador único del pedido.
            Debe ser un número entero mayor que cero.

        metodo_pago (str): método de pago.
            Valores permitidos: efectivo, tarjeta.

    RETORNO:
        dict: datos del pago registrado.
            - pago_id
            - pedido_id
            - cliente_id
            - importe
            - metodo_pago
            - fecha_pago

    REGLAS DE NEGOCIO:
        - El pedido debe existir.
        - Solo se pueden pagar pedidos pendientes.
        - El pedido no debe tener empleado asignado.
        - Cada pedido admite un único pago.
        - El importe se obtiene directamente del pedido.
        - No se permiten pagos parciales.
        - El registro del pago confirma el pedido.
        - No se modifican los detalles del pedido.
        - No se permite modificar ni eliminar el pago.
        - No se integra una pasarela de pago real.

    EXCEPCIONES:
        ValidationError: parámetros no válidos.
        NotFoundError: pedido no encontrado.
        ConflictError: el pedido no admite el pago.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: POST /pagos.
        Código HTTP recomendado en caso de éxito: 201.

    SEGURIDAD:
        El cliente solo podrá registrar pagos asociados
        a sus propios pedidos en el entorno simulado.

        En un entorno real, el registro deberá realizarse
        únicamente después de verificar el cobro.

        La autorización deberá comprobarse desde la API.

    TRANSACCIONES:
        La creación del pago y la confirmación del pedido
        se realizan dentro de una misma transacción.

        Si alguna operación falla, se ejecuta rollback().

    CONCURRENCIA:
        Se bloquea el pedido mediante SELECT FOR UPDATE
        para impedir pagos duplicados o eliminaciones
        simultáneas del pedido.
    """

    # 1. Validar el identificador del pedido.

    if type(pedido_id) is not int or pedido_id <= 0:
        raise ValidationError("Identificador de pedido no válido.")

    # 2. Validar el método de pago.

    if metodo_pago not in ("efectivo", "tarjeta"):
        raise ValidationError("El método de pago debe ser efectivo o tarjeta.")

    # 3. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 4. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()
        conexion.start_transaction()

        cursor = conexion.cursor(dictionary=True)

        # 5. Consultar y bloquear el pedido.
        #
        # Las operaciones de pago, eliminación,
        # reclamación y finalización utilizan el bloqueo
        # de la misma fila de pedidos.

        cursor.execute(
            """
            SELECT
                pedido_id,
                cliente_id,
                empleado_id,
                importe,
                estado
            FROM pedidos
            WHERE pedido_id = %s
            FOR UPDATE
            """,
            (pedido_id,),
        )

        pedido = cursor.fetchone()

        # 6. Comprobar si existe el pedido.

        if pedido is None:
            raise NotFoundError("Pedido no encontrado.")

        # 7. Comprobar el estado del pedido.

        if pedido["estado"] != "pendiente":
            raise ConflictError("Solo se pueden pagar pedidos pendientes.")

        # 8. Comprobar que no tiene empleado asignado.

        if pedido["empleado_id"] is not None:
            raise ConflictError("El pedido ya tiene un empleado asignado.")

        # 9. Comprobar si existe un pago asociado.

        cursor.execute(
            """
            SELECT pago_id
            FROM pagos
            WHERE pedido_id = %s
            FOR UPDATE
            """,
            (pedido_id,),
        )

        if cursor.fetchone() is not None:
            raise ConflictError("El pedido ya tiene un pago registrado.")

        # 10. Obtener el importe directamente del pedido.
        #
        # No se utilizan importes proporcionados
        # por el Frontend.

        importe = pedido["importe"]

        # 11. Crear el registro del pago.

        cursor.execute(
            """
            INSERT INTO pagos (
                pedido_id,
                importe,
                metodo_pago
            )
            VALUES (%s, %s, %s)
            """,
            (pedido_id, importe, metodo_pago),
        )

        # 12. Recuperar el pago_id generado.

        pago_id = cursor.lastrowid

        # 13. Confirmar el pedido.
        #
        # El pago y el cambio de estado forman parte
        # de la misma transacción.

        cursor.execute(
            """
            UPDATE pedidos
            SET estado = 'confirmado'
            WHERE pedido_id = %s
            """,
            (pedido_id,),
        )

        # 14. Recuperar los datos del pago registrado.
        #
        # fecha_pago se obtiene directamente de MySQL.

        cursor.execute(
            """
            SELECT
                pg.pago_id,
                pg.pedido_id,
                p.cliente_id,
                pg.importe,
                pg.metodo_pago,
                pg.fecha_pago
            FROM pagos pg
            JOIN pedidos p
                ON pg.pedido_id = p.pedido_id
            WHERE pg.pago_id = %s
            """,
            (pago_id,),
        )

        pago = cursor.fetchone()

        # 15. Confirmar todas las operaciones.

        conexion.commit()

        # 16. Devolver los datos del pago registrado.

        return pago

    except (NotFoundError, ConflictError):
        # 17. Revertir los cambios ante errores controlados.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 18. Revertir los cambios ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        # El error 1062 corresponde a una clave duplicada.
        #
        # La restricción UNIQUE de pagos.pedido_id
        # protege frente a pagos duplicados.

        if e.errno == 1062:
            raise ConflictError("El pedido ya tiene un pago registrado.") from e

        if e.errno in (1205, 1213):
            raise ConflictError(
                "Conflicto durante el registro del pago. Inténtelo de nuevo."
            ) from e

        raise DatabaseError("No se ha podido registrar el pago.") from e

    finally:
        # 19. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")
