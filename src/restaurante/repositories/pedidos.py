import logging
from datetime import date
from decimal import Decimal

import mysql.connector

from restaurante.core.exceptions import ConflictError, DatabaseError, NotFoundError, ValidationError
from restaurante.database.connection import get_connection

logger = logging.getLogger(__name__)


def _limpiar_sin_interrumpir(accion, descripcion):
    """
    Ejecuta una tarea de limpieza y registra, sin propagar,
    los errores de MySQL.

    La transacción ya está confirmada o revertida: un fallo
    posterior no debe cambiar el resultado de la operación.
    """

    try:
        accion()
    except mysql.connector.Error:
        logger.warning("No se ha podido %s.", descripcion, exc_info=True)


# ============================================================
# MÓDULO 06 — GESTIÓN DE PEDIDOS
# ============================================================
#
# OBJETIVO:
# Gestionar los pedidos realizados por los clientes
# y su posterior tratamiento por los empleados.
#
# REGLAS GENERALES:
# - Cada pedido pertenece a un cliente registrado.
# - Cada pedido contiene al menos un menú.
# - El empleado se asigna después del pago.
# - Estados: pendiente, confirmado y finalizado.
# - El importe se calcula exclusivamente en el Backend.
# - Los precios unitarios se conservan en pedido_menu.
# - La clave primaria de pedido_menu es compuesta:
#   (pedido_id, menu_id).
# - No se permite modificar un pedido ya creado.
# - Solo se permite eliminar pedidos pendientes sin pago.
# - Los pedidos pagados forman parte del historial.
# - La confirmación del pago corresponde al módulo 07.
#
# ============================================================


# ------------------------------------------------------------
# 06.01 — CONSULTA GENERAL DE PEDIDOS
# ------------------------------------------------------------


def ver_pedidos(
    cliente_id=None,
    empleado_id=None,
    estado=None,
    fecha=None,
    sin_asignar=False,
    limit=10,
    offset=0,
):
    """
    Consulta los pedidos registrados en el restaurante.

    PARÁMETROS:
        cliente_id (int): filtro opcional por cliente.
        empleado_id (int): filtro opcional por empleado.
        estado (str): filtro opcional por estado.
            Valores permitidos:
            pendiente, confirmado y finalizado.
        fecha (str): fecha en formato YYYY-MM-DD.
        sin_asignar (bool): permite consultar pedidos
            que todavía no tienen empleado asignado.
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

        Cada pedido contiene:
            - pedido_id
            - num_pedido
            - cliente_id
            - empleado_id
            - fecha
            - importe
            - estado

    REGLAS DE NEGOCIO:
        - Los filtros pueden combinarse.
        - No se permite combinar empleado_id
          con sin_asignar=True.
        - La ausencia de resultados devuelve una lista vacía.
        - No se incluyen los detalles de pedido_menu.
        - La consulta no modifica ningún dato.
        - Los pedidos más recientes aparecen primero.

    EXCEPCIONES:
        ValidationError: parámetros no válidos.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /pedidos.
        Código HTTP recomendado: 200.

    SEGURIDAD:
        El cliente solo podrá consultar sus propios pedidos.
        Los empleados podrán consultar los pedidos
        necesarios para realizar su trabajo.
        El administrador podrá consultar todos los pedidos.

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

    for campo, valor in (("cliente_id", cliente_id), ("empleado_id", empleado_id)):
        if valor is not None:
            if type(valor) is not int or valor <= 0:
                raise ValidationError(f"El campo {campo} no es válido.")

            condiciones.append(f"p.{campo} = %s")
            parametros.append(valor)

    # 4. Validar el filtro por estado.

    if estado is not None:
        if estado not in ("pendiente", "confirmado", "finalizado"):
            raise ValidationError("Estado del pedido no válido.")

        condiciones.append("p.estado = %s")
        parametros.append(estado)

    # 5. Validar el filtro por fecha.

    if fecha is not None:
        if not isinstance(fecha, str):
            raise ValidationError("La fecha debe tener el formato YYYY-MM-DD.")

        try:
            fecha_validada = date.fromisoformat(fecha)

            if fecha_validada.isoformat() != fecha:
                raise ValueError

        except ValueError as e:
            raise ValidationError("La fecha debe tener el formato YYYY-MM-DD.") from e

        condiciones.append("DATE(p.fecha) = %s")
        parametros.append(fecha_validada)

    # 6. Validar el filtro de pedidos sin asignar.

    if type(sin_asignar) is not bool:
        raise ValidationError("sin_asignar debe ser un valor booleano.")

    if sin_asignar:
        if empleado_id is not None:
            raise ValidationError("No se puede combinar empleado_id con sin_asignar=True.")

        condiciones.append("p.empleado_id IS NULL")

    # 7. Construir la cláusula WHERE.

    relacion = """
        FROM pedidos p
    """

    where = " WHERE " + " AND ".join(condiciones) if condiciones else ""

    # 8. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 9. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 10. Obtener el total de registros filtrados.

        sql_total = "SELECT COUNT(*) AS total " + relacion + where

        cursor.execute(sql_total, tuple(parametros))

        total = cursor.fetchone()["total"]

        # 11. Consultar los pedidos.

        sql = """
            SELECT
                p.pedido_id,
                p.num_pedido,
                p.cliente_id,
                p.empleado_id,
                p.fecha,
                p.importe,
                p.estado
        """

        sql += relacion + where

        sql += """
            ORDER BY p.fecha DESC, p.pedido_id DESC
            LIMIT %s OFFSET %s
        """

        cursor.execute(sql, tuple(parametros + [limit, offset]))

        pedidos = cursor.fetchall()

        # 12. Devolver los datos y la paginación.

        return {"total": total, "limit": limit, "offset": offset, "datos": pedidos}

    except mysql.connector.Error as e:
        # 13. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se han podido consultar los pedidos.") from e

    finally:
        # 14. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 06.02 — CONSULTA INDIVIDUAL DE UN PEDIDO
# ------------------------------------------------------------


def ver_pedido(pedido_id):
    """
    Consulta un pedido específico junto con todos
    los menús incluidos en el mismo.

    PARÁMETROS:
        pedido_id (int): identificador único del pedido.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos completos del pedido.
            - pedido_id
            - num_pedido
            - cliente_id
            - empleado_id
            - fecha
            - importe
            - estado
            - detalles: lista de menús incluidos.

        Cada detalle contiene:
            - menu_id
            - nombre_menu
            - cantidad
            - precio_unitario
            - subtotal

    REGLAS DE NEGOCIO:
        - Se consulta el pedido mediante su clave primaria.
        - Un pedido contiene uno o varios menús.
        - Cada combinación de pedido_id y menu_id
          identifica un único detalle.
        - Se utiliza el precio histórico almacenado
          en pedido_menu.
        - El subtotal se calcula multiplicando la cantidad
          por el precio unitario histórico.
        - No se incluyen los datos del pago.
        - La consulta no modifica ningún dato.

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: pedido no encontrado.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /pedidos/{pedido_id}.
        Código HTTP recomendado en caso de éxito: 200.

    SEGURIDAD:
        El cliente solo podrá consultar sus propios pedidos.
        Los empleados podrán consultar los pedidos
        necesarios para realizar su trabajo.
        El administrador podrá consultar todos los pedidos.

        La autorización deberá comprobarse desde la API.

    CONSISTENCIA:
        La cabecera y los detalles se consultan dentro
        de una misma transacción de lectura consistente.
    """

    # 1. Validar el identificador recibido.

    if type(pedido_id) is not int or pedido_id <= 0:
        raise ValidationError("Identificador de pedido no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión e iniciar
        # una transacción de lectura consistente.

        conexion = get_connection()

        conexion.start_transaction(
            consistent_snapshot=True, isolation_level="REPEATABLE READ", readonly=True
        )

        cursor = conexion.cursor(dictionary=True)

        # 4. Consultar la cabecera del pedido.

        sql_pedido = """
            SELECT
                pedido_id,
                num_pedido,
                cliente_id,
                empleado_id,
                fecha,
                importe,
                estado
            FROM pedidos
            WHERE pedido_id = %s
        """

        cursor.execute(sql_pedido, (pedido_id,))

        pedido = cursor.fetchone()

        # 5. Comprobar si existe el pedido.

        if pedido is None:
            raise NotFoundError("Pedido no encontrado.")

        # 6. Consultar todos los detalles del pedido.
        #
        # Se utiliza el precio histórico de pedido_menu,
        # no el precio actual de la tabla menus.

        sql_detalles = """
            SELECT
                pm.menu_id,
                m.nombre_menu,
                pm.cantidad,
                pm.precio_unitario,
                pm.cantidad * pm.precio_unitario AS subtotal
            FROM pedido_menu pm
            JOIN menus m
                ON pm.menu_id = m.menu_id
            WHERE pm.pedido_id = %s
            ORDER BY pm.menu_id
        """

        cursor.execute(sql_detalles, (pedido_id,))

        detalles = cursor.fetchall()

        # 7. Incorporar los detalles al pedido.

        pedido["detalles"] = detalles

        # 8. Finalizar la transacción de lectura.

        conexion.commit()

        # 9. Devolver el pedido completo.

        return pedido

    except NotFoundError:
        # 10. Finalizar la transacción ante
        # la ausencia del pedido solicitado.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 11. Gestionar los errores internos de MySQL.

        if conexion is not None:
            conexion.rollback()

        raise DatabaseError("No se ha podido consultar el pedido.") from e

    finally:
        # 12. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 06.03 — CREACIÓN DE UN PEDIDO
# ------------------------------------------------------------


def crear_pedido(cliente_id, menus):
    """
    Crea un pedido y todos sus detalles dentro de
    una misma transacción.

    PARÁMETROS:
        cliente_id (int): identificador del cliente.
            Debe ser un número entero mayor que cero.

        menus (list[dict]): menús seleccionados.

            Cada elemento debe contener:
                - menu_id (int)
                - cantidad (int)

    EJEMPLO:
        crear_pedido(
            cliente_id=1,
            menus=[
                {"menu_id": 1, "cantidad": 2},
                {"menu_id": 3, "cantidad": 1}
            ]
        )

    RETORNO:
        dict: pedido creado con todos sus detalles.
            - pedido_id
            - num_pedido
            - cliente_id
            - empleado_id
            - fecha
            - importe
            - estado
            - detalles

    REGLAS DE NEGOCIO:
        - El cliente debe existir.
        - El pedido debe contener al menos un menú.
        - Las cantidades deben ser números enteros positivos.
        - Los menús repetidos se agrupan automáticamente.
        - Solo se permiten menús activos y disponibles.
        - El precio se obtiene directamente de MySQL.
        - El importe se calcula exclusivamente en el Backend.
        - Se conserva el precio unitario histórico.
        - El número del pedido se genera por día.
        - El estado inicial es pendiente.
        - El empleado inicial es None.
        - No se permite modificar el pedido posteriormente.

    EXCEPCIONES:
        ValidationError: datos de entrada no válidos.
        NotFoundError: cliente o menú no encontrado.
        ConflictError: menú no disponible o conflicto
            durante la creación del pedido.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: POST /pedidos.
        Código HTTP recomendado en caso de éxito: 201.

    SEGURIDAD:
        El cliente_id deberá obtenerse de la identidad
        del usuario autenticado.

        No se debe confiar en precios ni importes
        proporcionados por el Frontend.

    TRANSACCIONES:
        La cabecera y todos los detalles se crean
        dentro de una misma transacción.

        Si alguna operación falla, se ejecuta rollback().

    CONCURRENCIA:
        Se utiliza un bloqueo nombrado de MySQL para
        serializar la generación del número de pedido.

        El bloqueo debe liberarse después de finalizar
        la transacción.
    """

    # 1. Validar el identificador del cliente.

    if type(cliente_id) is not int or cliente_id <= 0:
        raise ValidationError("Identificador de cliente no válido.")

    # 2. Validar la lista de menús.

    if not isinstance(menus, list) or not menus:
        raise ValidationError("El pedido debe contener al menos un menú.")

    # 3. Validar los detalles y agrupar menús repetidos.
    #
    # La clave primaria de pedido_menu es compuesta:
    # (pedido_id, menu_id).
    #
    # Cada menú debe aparecer una sola vez por pedido.

    cantidades = {}

    for menu in menus:
        if not isinstance(menu, dict):
            raise ValidationError("Cada menú debe ser un diccionario.")

        if set(menu) != {"menu_id", "cantidad"}:
            raise ValidationError("Cada menú debe contener únicamente menu_id y cantidad.")

        menu_id = menu["menu_id"]
        cantidad = menu["cantidad"]

        if type(menu_id) is not int or menu_id <= 0:
            raise ValidationError("Identificador de menú no válido.")

        if type(cantidad) is not int or cantidad <= 0:
            raise ValidationError("La cantidad debe ser un entero positivo.")

        cantidades[menu_id] = cantidades.get(menu_id, 0) + cantidad

        # Evitar superar el rango de INT de MySQL.

        if cantidades[menu_id] > 2147483647:
            raise ValidationError("La cantidad del menú supera el máximo permitido.")

    # 4. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    bloqueo_obtenido = False
    nombre_bloqueo = "restaurante.crear_pedido"

    try:
        # 5. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()

        conexion.start_transaction(isolation_level="READ COMMITTED")

        cursor = conexion.cursor(dictionary=True)

        # 6. Obtener el bloqueo nombrado de MySQL.
        #
        # Solo una operación de creación de pedidos puede
        # generar la numeración al mismo tiempo.
        #
        # El segundo parámetro indica el tiempo máximo
        # de espera, expresado en segundos.

        cursor.execute(
            """
            SELECT GET_LOCK(%s, %s) AS bloqueo
            """,
            (nombre_bloqueo, 10),
        )

        resultado_bloqueo = cursor.fetchone()

        if resultado_bloqueo["bloqueo"] == 0:
            raise ConflictError("El sistema está ocupado. Inténtelo de nuevo.")

        if resultado_bloqueo["bloqueo"] != 1:
            raise DatabaseError("No se ha podido obtener el bloqueo.")

        bloqueo_obtenido = True

        # 7. Comprobar y bloquear el cliente.

        cursor.execute(
            """
            SELECT cliente_id
            FROM clientes
            WHERE cliente_id = %s
            FOR SHARE
            """,
            (cliente_id,),
        )

        if cursor.fetchone() is None:
            raise NotFoundError("Cliente no encontrado.")

        # 8. Preparar el importe y los detalles.

        importe = Decimal("0.00")
        detalles = []

        # 9. Consultar los menús seleccionados.
        #
        # Se utiliza un orden fijo de acceso a los menús
        # para reducir posibles conflictos de bloqueo.

        for menu_id in sorted(cantidades):
            cursor.execute(
                """
                SELECT
                    m.menu_id,
                    m.nombre_menu,
                    m.menu_precio,
                    m.menu_activo,
                    pe.disponible AS entrante_disponible,
                    pp.disponible AS principal_disponible,
                    po.disponible AS postre_disponible,
                    pb.disponible AS bebida_disponible

                FROM menus m

                JOIN platos pe
                    ON m.entrante = pe.plato_id

                JOIN platos pp
                    ON m.principal = pp.plato_id

                JOIN platos po
                    ON m.postre = po.plato_id

                JOIN platos pb
                    ON m.bebida = pb.plato_id

                WHERE m.menu_id = %s

                FOR SHARE
                """,
                (menu_id,),
            )

            menu = cursor.fetchone()

            if menu is None:
                raise NotFoundError(f"Menú {menu_id} no encontrado.")

            # 10. Comprobar la disponibilidad del menú.

            if menu["menu_activo"] != 1:
                raise ConflictError(f"El menú {menu_id} no está activo.")

            if not all(
                menu[campo] == 1
                for campo in (
                    "entrante_disponible",
                    "principal_disponible",
                    "postre_disponible",
                    "bebida_disponible",
                )
            ):
                raise ConflictError(f"El menú {menu_id} contiene platos no disponibles.")

            # 11. Calcular el subtotal utilizando
            # el precio almacenado en la base de datos.

            cantidad = cantidades[menu_id]
            precio_unitario = menu["menu_precio"]

            subtotal = cantidad * precio_unitario

            importe += subtotal

            detalles.append(
                {
                    "menu_id": menu_id,
                    "nombre_menu": menu["nombre_menu"],
                    "cantidad": cantidad,
                    "precio_unitario": precio_unitario,
                    "subtotal": subtotal,
                }
            )

        # 12. Validar el importe total.
        #
        # DECIMAL(10,2) permite un máximo
        # de 99999999.99.

        if not Decimal("0.00") < importe <= Decimal("99999999.99"):
            raise ValidationError("El importe total del pedido no es válido.")

        # 13. Obtener la fecha y hora desde MySQL.
        #
        # Se utiliza la misma fecha para generar el número
        # diario y para registrar el pedido.

        cursor.execute(
            """
            SELECT CURRENT_TIMESTAMP AS fecha
            """
        )

        fecha = cursor.fetchone()["fecha"]

        # 14. Generar el número diario del pedido.
        #
        # GET_LOCK protege esta operación frente
        # a otras llamadas de crear_pedido().

        cursor.execute(
            """
            SELECT
                COALESCE(MAX(num_pedido), 0) + 1
                AS siguiente_numero
            FROM pedidos
            WHERE DATE(fecha) = %s
            """,
            (fecha.date(),),
        )

        num_pedido = cursor.fetchone()["siguiente_numero"]

        # 15. Crear la cabecera del pedido.

        cursor.execute(
            """
            INSERT INTO pedidos (
                cliente_id,
                empleado_id,
                num_pedido,
                fecha,
                importe,
                estado
            )
            VALUES (
                %s,
                NULL,
                %s,
                %s,
                %s,
                'pendiente'
            )
            """,
            (cliente_id, num_pedido, fecha, importe),
        )

        # 16. Recuperar el pedido_id generado.

        pedido_id = cursor.lastrowid

        # 17. Preparar los registros de pedido_menu.
        #
        # Cada combinación de pedido_id y menu_id
        # constituye una clave primaria única.

        registros = [
            (pedido_id, detalle["menu_id"], detalle["cantidad"], detalle["precio_unitario"])
            for detalle in detalles
        ]

        # 18. Insertar todos los detalles del pedido.

        cursor.executemany(
            """
            INSERT INTO pedido_menu (
                pedido_id,
                menu_id,
                cantidad,
                precio_unitario
            )
            VALUES (%s, %s, %s, %s)
            """,
            registros,
        )

        # 19. Preparar los datos del pedido creado.

        pedido = {
            "pedido_id": pedido_id,
            "num_pedido": num_pedido,
            "cliente_id": cliente_id,
            "empleado_id": None,
            "fecha": fecha,
            "importe": importe,
            "estado": "pendiente",
            "detalles": detalles,
        }

        # 20. Confirmar la creación del pedido completo.

        conexion.commit()

        # 21. Devolver el pedido creado.

        return pedido

    except (ValidationError, NotFoundError, ConflictError, DatabaseError):
        # 22. Revertir los cambios ante errores controlados.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 23. Revertir los cambios ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        if e.errno in (1062, 1205, 1213):
            raise ConflictError(
                "Conflicto durante la creación del pedido. Inténtelo de nuevo."
            ) from e

        raise DatabaseError("No se ha podido crear el pedido.") from e

    finally:
        # 24. Liberar el bloqueo nombrado.
        #
        # GET_LOCK no se libera automáticamente
        # mediante commit() o rollback().

        def liberar_bloqueo():
            cursor.execute(
                """
                SELECT RELEASE_LOCK(%s) AS liberado
                """,
                (nombre_bloqueo,),
            )

            cursor.fetchone()

        # Un error aquí no debe ocultar un pedido ya creado:
        # el cliente podría repetirlo y duplicarlo.

        try:
            if bloqueo_obtenido and cursor is not None:
                _limpiar_sin_interrumpir(liberar_bloqueo, "liberar el bloqueo de pedidos")

        finally:
            # 25. Liberar los recursos utilizados.

            try:
                if cursor is not None:
                    _limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
            finally:
                if conexion is not None:
                    _limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")


# ------------------------------------------------------------
# 06.04 — ELIMINACIÓN CONDICIONADA DE UN PEDIDO
# ------------------------------------------------------------


def eliminar_pedido(pedido_id):
    """
    Elimina físicamente un pedido pendiente
    y todos sus detalles asociados.

    PARÁMETROS:
        pedido_id (int): identificador único del pedido.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos completos del pedido eliminado.
            - pedido_id
            - num_pedido
            - cliente_id
            - empleado_id
            - fecha
            - importe
            - estado
            - detalles

    REGLAS DE NEGOCIO:
        - Solo se permite eliminar pedidos pendientes.
        - El pedido no debe tener ningún pago asociado.
        - El pedido no debe tener empleado asignado.
        - No se eliminan pedidos confirmados ni finalizados.
        - No se eliminan pagos históricos.
        - Se eliminan todos los detalles asociados.
        - El pedido eliminado no puede recuperarse.

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: pedido no encontrado.
        ConflictError: el pedido no puede eliminarse.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: DELETE /pedidos/{pedido_id}.
        Código HTTP recomendado en caso de éxito: 200.

    SEGURIDAD:
        El cliente solo podrá eliminar sus propios pedidos
        pendientes.

        El administrador podrá eliminar pedidos pendientes
        siempre que se cumplan las reglas de negocio.

        La autorización deberá comprobarse desde la API.

    TRANSACCIONES:
        La eliminación de la cabecera y de los detalles
        se realiza dentro de una misma transacción.

        Si alguna operación falla, se ejecuta rollback().

    CONCURRENCIA:
        Se bloquea el pedido mediante SELECT FOR UPDATE
        para impedir que otra operación modifique su estado
        durante la eliminación.
    """

    # 1. Validar el identificador recibido.

    if type(pedido_id) is not int or pedido_id <= 0:
        raise ValidationError("Identificador de pedido no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()
        conexion.start_transaction()

        cursor = conexion.cursor(dictionary=True)

        # 4. Consultar y bloquear el pedido.

        cursor.execute(
            """
            SELECT
                pedido_id,
                num_pedido,
                cliente_id,
                empleado_id,
                fecha,
                importe,
                estado
            FROM pedidos
            WHERE pedido_id = %s
            FOR UPDATE
            """,
            (pedido_id,),
        )

        pedido = cursor.fetchone()

        # 5. Comprobar si existe el pedido.

        if pedido is None:
            raise NotFoundError("Pedido no encontrado.")

        # 6. Comprobar el estado del pedido.

        if pedido["estado"] != "pendiente":
            raise ConflictError("Solo se pueden eliminar pedidos pendientes.")

        # 7. Comprobar que no tiene empleado asignado.

        if pedido["empleado_id"] is not None:
            raise ConflictError("No se puede eliminar un pedido con empleado asignado.")

        # 8. Comprobar si existe un pago asociado.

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
            raise ConflictError("No se puede eliminar un pedido pagado.")

        # 9. Recuperar los detalles antes de eliminarlos.

        cursor.execute(
            """
            SELECT
                pm.menu_id,
                m.nombre_menu,
                pm.cantidad,
                pm.precio_unitario,
                pm.cantidad * pm.precio_unitario AS subtotal
            FROM pedido_menu pm
            JOIN menus m
                ON pm.menu_id = m.menu_id
            WHERE pm.pedido_id = %s
            ORDER BY pm.menu_id
            FOR SHARE
            """,
            (pedido_id,),
        )

        pedido["detalles"] = cursor.fetchall()

        # 10. Eliminar todos los detalles asociados.
        #
        # La clave primaria de pedido_menu es compuesta:
        # (pedido_id, menu_id).
        #
        # En este caso se eliminan todos los detalles
        # pertenecientes al mismo pedido.

        cursor.execute(
            """
            DELETE FROM pedido_menu
            WHERE pedido_id = %s
            """,
            (pedido_id,),
        )

        # 11. Eliminar la cabecera del pedido.

        cursor.execute(
            """
            DELETE FROM pedidos
            WHERE pedido_id = %s
            """,
            (pedido_id,),
        )

        # 12. Confirmar ambas eliminaciones.

        conexion.commit()

        # 13. Devolver los datos del pedido eliminado.

        return pedido

    except (NotFoundError, ConflictError):
        # 14. Revertir los cambios ante errores controlados.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 15. Revertir todos los cambios ante errores
        # internos de MySQL.

        if conexion is not None:
            conexion.rollback()

        if e.errno == 1451:
            raise ConflictError(
                "No se puede eliminar el pedido porque tiene registros asociados."
            ) from e

        if e.errno in (1205, 1213):
            raise ConflictError(
                "Conflicto durante la eliminación del pedido. Inténtelo de nuevo."
            ) from e

        raise DatabaseError("No se ha podido eliminar el pedido.") from e

    finally:
        # 16. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 06.05 — RECLAMACIÓN DE UN PEDIDO
# ------------------------------------------------------------


def reclamar_pedido(pedido_id, empleado_id):
    """
    Asigna un pedido confirmado a un empleado del restaurante.

    PARÁMETROS:
        pedido_id (int): identificador único del pedido.
            Debe ser un número entero mayor que cero.

        empleado_id (int): identificador del empleado.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos del pedido asignado.
            - pedido_id
            - num_pedido
            - cliente_id
            - empleado_id
            - fecha
            - importe
            - estado

    REGLAS DE NEGOCIO:
        - El empleado debe existir.
        - El empleado debe tener una cuenta de usuario
          con rol empleado o admin.
        - El pedido debe existir.
        - Solo se pueden reclamar pedidos confirmados.
        - El pedido debe tener un pago asociado.
        - El pedido no debe tener otro empleado asignado.
        - No se permite reasignar pedidos.
        - La reclamación no modifica el estado del pedido.
        - No se modifican los detalles ni el importe.

    EXCEPCIONES:
        ValidationError: identificadores no válidos.
        NotFoundError: pedido o empleado no encontrado.
        ConflictError: pedido no disponible para reclamar.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado:
            PATCH /pedidos/{pedido_id}/reclamar.

        Código HTTP recomendado en caso de éxito: 200.

    SEGURIDAD:
        El empleado_id deberá obtenerse de la identidad
        del usuario autenticado.

        No se debe permitir que un empleado reclame
        pedidos en nombre de otro empleado.

        La autorización deberá comprobarse desde la API.

    TRANSACCIONES:
        La validación y la asignación del pedido se realizan
        dentro de una misma transacción.

        Si alguna operación falla, se ejecuta rollback().

    CONCURRENCIA:
        Se bloquea el pedido mediante SELECT FOR UPDATE
        para impedir reclamaciones simultáneas.
    """

    # 1. Validar los identificadores recibidos.

    for campo, valor in (("pedido_id", pedido_id), ("empleado_id", empleado_id)):
        if type(valor) is not int or valor <= 0:
            raise ValidationError(f"El campo {campo} no es válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()
        conexion.start_transaction()

        cursor = conexion.cursor(dictionary=True)

        # 4. Comprobar que el empleado existe
        # y dispone de una cuenta con un rol permitido.

        cursor.execute(
            """
            SELECT e.empleado_id
            FROM empleados e
            JOIN usuarios u
                ON e.empleado_id = u.empleado_id
            JOIN roles r
                ON u.rol_id = r.rol_id
            WHERE e.empleado_id = %s
                AND r.tipo_roles IN ('empleado', 'admin')
            FOR SHARE
            """,
            (empleado_id,),
        )

        if cursor.fetchone() is None:
            raise NotFoundError("Empleado no encontrado.")

        # 5. Consultar y bloquear el pedido.

        cursor.execute(
            """
            SELECT
                pedido_id,
                num_pedido,
                cliente_id,
                empleado_id,
                fecha,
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

        if pedido["estado"] != "confirmado":
            raise ConflictError("Solo se pueden reclamar pedidos confirmados.")

        # 8. Comprobar que no tiene empleado asignado.

        if pedido["empleado_id"] is not None:
            raise ConflictError("El pedido ya tiene un empleado asignado.")

        # 9. Comprobar que existe un pago asociado.

        cursor.execute(
            """
            SELECT pago_id, importe
            FROM pagos
            WHERE pedido_id = %s
            FOR SHARE
            """,
            (pedido_id,),
        )

        pago = cursor.fetchone()

        if pago is None:
            raise ConflictError("El pedido no tiene un pago asociado.")

        # 10. Comprobar la consistencia del importe.

        if pago["importe"] != pedido["importe"]:
            raise ConflictError("El importe del pago no coincide con el importe del pedido.")

        # 11. Asignar el pedido al empleado.
        #
        # No se modifica el estado confirmado.

        cursor.execute(
            """
            UPDATE pedidos
            SET empleado_id = %s
            WHERE pedido_id = %s
            """,
            (empleado_id, pedido_id),
        )

        # 12. Actualizar los datos de retorno.

        pedido["empleado_id"] = empleado_id

        # 13. Confirmar la asignación.

        conexion.commit()

        # 14. Devolver el pedido asignado.

        return pedido

    except (NotFoundError, ConflictError):
        # 15. Revertir los cambios ante errores controlados.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 16. Revertir los cambios ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        if e.errno in (1205, 1213):
            raise ConflictError(
                "Conflicto durante la reclamación del pedido. Inténtelo de nuevo."
            ) from e

        raise DatabaseError("No se ha podido reclamar el pedido.") from e

    finally:
        # 17. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 06.06 — FINALIZACIÓN DE UN PEDIDO
# ------------------------------------------------------------


def finalizar_pedido(pedido_id, empleado_id):
    """
    Finaliza un pedido confirmado y previamente
    asignado al empleado responsable.

    PARÁMETROS:
        pedido_id (int): identificador único del pedido.
            Debe ser un número entero mayor que cero.

        empleado_id (int): identificador del empleado
            responsable del pedido.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos del pedido finalizado.
            - pedido_id
            - num_pedido
            - cliente_id
            - empleado_id
            - fecha
            - importe
            - estado

    REGLAS DE NEGOCIO:
        - El empleado debe existir.
        - El empleado debe tener una cuenta con rol
          empleado o admin.
        - El pedido debe existir.
        - Solo se pueden finalizar pedidos confirmados.
        - El pedido debe tener un empleado asignado.
        - Solo el empleado responsable puede finalizarlo.
        - El pedido debe tener un pago asociado.
        - El importe del pago debe coincidir con
          el importe del pedido.
        - No se permite finalizar dos veces un pedido.
        - No se modifican los detalles, el importe
          ni el empleado asignado.
        - El estado finalizado es definitivo.

    EXCEPCIONES:
        ValidationError: identificadores no válidos.
        NotFoundError: pedido o empleado no encontrado.
        ConflictError: el pedido no puede finalizarse.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado:
            PATCH /pedidos/{pedido_id}/finalizar.

        Código HTTP recomendado en caso de éxito: 200.

    SEGURIDAD:
        El empleado_id deberá obtenerse de la identidad
        del usuario autenticado.

        La autorización deberá comprobarse desde la API.

    TRANSACCIONES:
        Todas las validaciones y la modificación del
        estado se realizan dentro de una misma transacción.

        Si alguna operación falla, se ejecuta rollback().

    CONCURRENCIA:
        Se bloquea el pedido mediante SELECT FOR UPDATE
        para impedir finalizaciones simultáneas.
    """

    # 1. Validar los identificadores recibidos.

    for campo, valor in (("pedido_id", pedido_id), ("empleado_id", empleado_id)):
        if type(valor) is not int or valor <= 0:
            raise ValidationError(f"El campo {campo} no es válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()
        conexion.start_transaction()

        cursor = conexion.cursor(dictionary=True)

        # 4. Comprobar que el empleado existe
        # y dispone de una cuenta con un rol permitido.

        cursor.execute(
            """
            SELECT e.empleado_id
            FROM empleados e
            JOIN usuarios u
                ON e.empleado_id = u.empleado_id
            JOIN roles r
                ON u.rol_id = r.rol_id
            WHERE e.empleado_id = %s
                AND r.tipo_roles IN ('empleado', 'admin')
            FOR SHARE
            """,
            (empleado_id,),
        )

        if cursor.fetchone() is None:
            raise NotFoundError("Empleado no encontrado.")

        # 5. Consultar y bloquear el pedido.

        cursor.execute(
            """
            SELECT
                pedido_id,
                num_pedido,
                cliente_id,
                empleado_id,
                fecha,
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

        if pedido["estado"] != "confirmado":
            raise ConflictError("Solo se pueden finalizar pedidos confirmados.")

        # 8. Comprobar que el pedido tiene
        # un empleado asignado.

        if pedido["empleado_id"] is None:
            raise ConflictError("El pedido todavía no tiene un empleado asignado.")

        # 9. Comprobar que el empleado es
        # el responsable del pedido.

        if pedido["empleado_id"] != empleado_id:
            raise ConflictError("El pedido está asignado a otro empleado.")

        # 10. Comprobar que existe un pago asociado.

        cursor.execute(
            """
            SELECT pago_id, importe
            FROM pagos
            WHERE pedido_id = %s
            FOR SHARE
            """,
            (pedido_id,),
        )

        pago = cursor.fetchone()

        if pago is None:
            raise ConflictError("El pedido no tiene un pago asociado.")

        # 11. Comprobar la consistencia del importe.

        if pago["importe"] != pedido["importe"]:
            raise ConflictError("El importe del pago no coincide con el importe del pedido.")

        # 12. Actualizar el estado del pedido.

        cursor.execute(
            """
            UPDATE pedidos
            SET estado = 'finalizado'
            WHERE pedido_id = %s
            """,
            (pedido_id,),
        )

        # 13. Actualizar los datos de retorno.

        pedido["estado"] = "finalizado"

        # 14. Confirmar la finalización.

        conexion.commit()

        # 15. Devolver el pedido finalizado.

        return pedido

    except (NotFoundError, ConflictError):
        # 16. Revertir los cambios ante errores controlados.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 17. Revertir los cambios ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        if e.errno in (1205, 1213):
            raise ConflictError(
                "Conflicto durante la finalización del pedido. Inténtelo de nuevo."
            ) from e

        raise DatabaseError("No se ha podido finalizar el pedido.") from e

    finally:
        # 18. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()
