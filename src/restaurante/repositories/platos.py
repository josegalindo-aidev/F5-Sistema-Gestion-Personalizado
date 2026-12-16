from decimal import Decimal, InvalidOperation

import mysql.connector

from restaurante.core.exceptions import ConflictError, DatabaseError, NotFoundError, ValidationError
from restaurante.database.cleanup import limpiar_sin_interrumpir
from restaurante.database.connection import get_connection

# ============================================================
# MÓDULO 01 — GESTIÓN DE PLATOS
# ============================================================


def ver_platos(tipo=None, disponible=None, limit=10, offset=0):
    """
    Consulta los platos con filtros opcionales y paginación.

    PARÁMETROS:
        tipo: categoría del plato.
            Valores: entrante, principal, postre, bebida.
            None significa que no se aplica este filtro.

        disponible: disponibilidad del plato.
            1 = disponible.
            0 = no disponible.
            None = todos los platos.

        limit: número máximo de registros por consulta.
            Valor por defecto: 10.
            Rango permitido: 1 a 100.

        offset: número de registros que se deben omitir.
            Valor por defecto: 0.

    RETORNO:
        Diccionario con la siguiente estructura:
            total: número total de registros filtrados.
            limit: límite solicitado.
            offset: desplazamiento solicitado.
            datos: lista de platos obtenidos.

        Si no existen resultados, devuelve una lista vacía
        dentro del diccionario, sin lanzar NotFoundError.

    EXCEPCIONES:
        ValidationError: parámetros no válidos.
        DatabaseError: error durante la consulta a MySQL.

    INTEGRACIÓN CON API:
        La API recibe los parámetros HTTP y llama a esta
        función. No necesita ejecutar consultas SQL.

        Si la API utiliza el número de página:
            offset = (page - 1) * limit
    """

    # 1. Validar los parámetros recibidos.

    tipos_validos = ("entrante", "principal", "postre", "bebida")

    if tipo is not None and tipo not in tipos_validos:
        raise ValidationError("Tipo de plato no válido.")

    if disponible is not None and disponible not in (0, 1):
        raise ValidationError("Disponibilidad no válida.")

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValidationError("El límite debe estar entre 1 y 100.")

    if type(offset) is not int or offset < 0:
        raise ValidationError("El offset debe ser un entero no negativo.")

    # 2. Construir los filtros dinámicos.
    # Los valores se pasan como parámetros para evitar
    # la inyección SQL.

    condiciones = []
    parametros = []

    if tipo is not None:
        condiciones.append("tipo = %s")
        parametros.append(tipo)

    if disponible is not None:
        condiciones.append("disponible = %s")
        parametros.append(disponible)

    where = ""

    if condiciones:
        where = " WHERE " + " AND ".join(condiciones)

    # 3. Inicializar los objetos de conexión y cursor.

    conexion = None
    cursor = None

    try:
        # 4. Establecer la conexión a MySQL.
        # dictionary=True devuelve cada fila como diccionario.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 5. Contar todos los registros que cumplen los filtros.
        # No se aplica paginación a esta consulta.

        sql_total = "SELECT COUNT(*) AS total FROM platos" + where

        cursor.execute(sql_total, tuple(parametros))

        total = cursor.fetchone()["total"]

        # 6. Obtener los registros de la página solicitada.
        # ORDER BY garantiza un orden estable de los resultados.

        sql_datos = (
            "SELECT plato_id, nombre_plato, tipo, precio, disponible "
            "FROM platos" + where + " ORDER BY plato_id LIMIT %s OFFSET %s"
        )

        cursor.execute(sql_datos, tuple(parametros + [limit, offset]))

        platos = cursor.fetchall()

        # 7. Devolver los datos y la información de paginación.

        return {"total": total, "limit": limit, "offset": offset, "datos": platos}

    except mysql.connector.Error as e:
        # 8. Convertir el error de MySQL en una excepción
        # propia del proyecto, sin exponer detalles internos.

        raise DatabaseError("No se ha podido consultar los platos.") from e

    finally:
        # 9. Liberar los recursos incluso si ocurre un error.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 01.02 — CONSULTA INDIVIDUAL DE UN PLATO
# ------------------------------------------------------------


def ver_plato(plato_id):
    """
    Consulta un plato específico mediante su clave primaria.

    PARÁMETROS:
        plato_id (int): identificador único del plato.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: diccionario con todos los campos del plato.

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: el plato no existe.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /platos/{plato_id}.

        Al tratarse de una consulta individual mediante
        una clave primaria, no requiere filtrado adicional
        ni paginación.
    """

    # 1. Validar el identificador recibido.

    if type(plato_id) is not int or plato_id <= 0:
        raise ValidationError("Identificador de plato no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 4. Ejecutar una consulta SQL parametrizada.

        sql = """
            SELECT plato_id, nombre_plato, tipo, precio, disponible
            FROM platos
            WHERE plato_id = %s
        """

        cursor.execute(sql, (plato_id,))

        # 5. Recuperar un único registro.

        plato = cursor.fetchone()

        # 6. Comprobar si existe el plato solicitado.

        if plato is None:
            raise NotFoundError("Plato no encontrado.")

        # 7. Devolver los datos del plato.

        return plato

    except mysql.connector.Error as e:
        # 8. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se ha podido consultar el plato.") from e

    finally:
        # 9. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 01.03 — CREACIÓN DE UN PLATO
# ------------------------------------------------------------


def crear_plato(nombre_plato, tipo, precio, disponible=1):
    """
    Crea un nuevo plato en la base de datos.

    PARÁMETROS:
        nombre_plato (str): nombre del plato.
            Obligatorio, máximo 100 caracteres.

        tipo (str): categoría del plato.
            Valores permitidos:
            entrante, principal, postre, bebida.

        precio (Decimal): precio individual del plato.
            Debe ser mayor o igual a cero.
            Máximo dos decimales.

        disponible (int/bool): disponibilidad del plato.
            1 = disponible.
            0 = no disponible.
            Valor por defecto: 1.

    RETORNO:
        dict: datos completos del plato creado, incluyendo el plato_id generado automáticamente.

    REGLAS DE NEGOCIO:
        - Se permite la existencia de platos con el mismo nombre.
        - Cada plato se identifica mediante su plato_id.
        - El identificador se genera mediante AUTO_INCREMENT.
        - Los platos no se venden individualmente al cliente.

    EXCEPCIONES:
        ValidationError: datos de entrada no válidos.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: POST /platos.
        Código HTTP recomendado en caso de éxito: 201.

    TRANSACCIONES:
        Si la operación finaliza correctamente, se ejecuta commit().
        Si ocurre un error antes del commit, se ejecuta rollback().
    """

    # 1. Validar y normalizar el nombre del plato.

    if not isinstance(nombre_plato, str):
        raise ValidationError("El nombre debe ser un texto.")

    nombre_plato = nombre_plato.strip()

    if not nombre_plato or len(nombre_plato) > 100:
        raise ValidationError("El nombre debe contener entre 1 y 100 caracteres.")

    # 2. Validar la categoría del plato.

    tipos_validos = ("entrante", "principal", "postre", "bebida")

    if tipo not in tipos_validos:
        raise ValidationError("Tipo de plato no válido.")

    # 3. Convertir y validar el precio.
    # Decimal evita errores de precisión en cantidades monetarias.

    try:
        precio = Decimal(str(precio))
    except (InvalidOperation, ValueError):
        raise ValidationError("Precio no válido.") from None

    if not precio.is_finite() or not 0 <= precio <= Decimal("99999999.99"):
        raise ValidationError("Precio fuera del rango permitido.")

    if precio != precio.quantize(Decimal("0.01")):
        raise ValidationError("El precio no puede tener más de dos decimales.")

    precio = precio.quantize(Decimal("0.01"))

    # 4. Validar la disponibilidad.

    if type(disponible) not in (int, bool) or disponible not in (0, 1):
        raise ValidationError("Disponibilidad no válida.")

    disponible = int(disponible)

    # 5. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 6. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 7. Insertar el nuevo plato.
        # El plato_id se genera automáticamente en MySQL.

        sql = """
            INSERT INTO platos
                (nombre_plato, tipo, precio, disponible)
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(sql, (nombre_plato, tipo, precio, disponible))

        # 8. Recuperar el identificador generado.

        plato_id = cursor.lastrowid

        # 9. Consultar los datos del plato recién creado
        # utilizando la misma conexión y transacción.

        cursor.execute(
            """
            SELECT plato_id, nombre_plato, tipo, precio, disponible
            FROM platos
            WHERE plato_id = %s
            """,
            (plato_id,),
        )

        plato = cursor.fetchone()

        # 10. Confirmar la transacción.

        conexion.commit()

        # 11. Devolver los datos completos del nuevo plato.

        return plato

    except mysql.connector.Error as e:
        # 12. Revertir los cambios no confirmados
        # si ocurre un error durante la operación.

        if conexion is not None:
            conexion.rollback()

        raise DatabaseError("No se ha podido crear el plato.") from e

    finally:
        # 13. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")


# ------------------------------------------------------------
# 01.04 — ACTUALIZACIÓN PARCIAL DE UN PLATO
# ------------------------------------------------------------


def actualizar_plato(plato_id, nombre_plato=None, tipo=None, precio=None, disponible=None):
    """
    Actualiza parcialmente los datos de un plato existente.

    PARÁMETROS:
        plato_id (int): identificador único del plato.
        nombre_plato (str): nuevo nombre del plato.
        tipo (str): nueva categoría del plato.
        precio (Decimal): nuevo precio individual.
        disponible (int/bool): nueva disponibilidad.

        Los parámetros opcionales con valor None no se
        modifican y conservan su valor actual.

    RETORNO:
        dict: datos completos del plato actualizado.

    REGLAS DE NEGOCIO:
        - El plato_id no se puede modificar.
        - Se permite la existencia de nombres duplicados.
        - Debe proporcionarse al menos un campo para actualizar.
        - No se permite cambiar la categoría de un plato
          que esté referenciado por algún menú.
        - Se permite modificar el nombre, precio y disponibilidad
          de un plato aunque forme parte de uno o varios menús.
        - El precio individual del plato es independiente
          del precio del menú.
        - La desactivación de un plato provoca la desactivación
          automática de todos los menús que lo contienen.
        - La reactivación de un plato no reactiva sus menús.

    EXCEPCIONES:
        ValidationError: parámetros no válidos.
        NotFoundError: el plato no existe.
        ConflictError: cambio de categoría incompatible
            con la composición de los menús existentes.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: PATCH /platos/{plato_id}.
        Código HTTP recomendado en caso de éxito: 200.

    TRANSACCIONES:
        La comprobación del plato, la validación de referencias
        y la actualización se realizan en la misma transacción.
    """

    # 1. Validar el identificador del plato.

    if type(plato_id) is not int or plato_id <= 0:
        raise ValidationError("Identificador de plato no válido.")

    # 2. Construir dinámicamente los campos que se modificarán.
    # Solo se incluyen los parámetros proporcionados.

    campos = []
    parametros = []

    # 2.1. Validar el nombre.

    if nombre_plato is not None:
        if not isinstance(nombre_plato, str):
            raise ValidationError("El nombre debe ser un texto.")

        nombre_plato = nombre_plato.strip()

        if not nombre_plato or len(nombre_plato) > 100:
            raise ValidationError("El nombre debe contener entre 1 y 100 caracteres.")

        campos.append("nombre_plato = %s")
        parametros.append(nombre_plato)

    # 2.2. Validar la categoría.

    if tipo is not None:
        tipos_validos = ("entrante", "principal", "postre", "bebida")

        if tipo not in tipos_validos:
            raise ValidationError("Tipo de plato no válido.")

        campos.append("tipo = %s")
        parametros.append(tipo)

    # 2.3. Validar el precio mediante Decimal.

    if precio is not None:
        try:
            precio = Decimal(str(precio))
        except (InvalidOperation, ValueError):
            raise ValidationError("Precio no válido.") from None

        if not precio.is_finite() or not 0 <= precio <= Decimal("99999999.99"):
            raise ValidationError("Precio fuera del rango permitido.")

        if precio != precio.quantize(Decimal("0.01")):
            raise ValidationError("El precio no puede tener más de dos decimales.")

        precio = precio.quantize(Decimal("0.01"))

        campos.append("precio = %s")
        parametros.append(precio)

    # 2.4. Validar la disponibilidad.

    if disponible is not None:
        if type(disponible) not in (int, bool) or disponible not in (0, 1):
            raise ValidationError("Disponibilidad no válida.")

        campos.append("disponible = %s")
        parametros.append(int(disponible))

    # 3. Comprobar que existe al menos un campo para modificar.

    if not campos:
        raise ValidationError("Debe proporcionar al menos un campo para actualizar.")

    # 4. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 5. Establecer la conexión e iniciar una transacción.

        conexion = get_connection()
        conexion.start_transaction()
        cursor = conexion.cursor(dictionary=True)

        # 6. Consultar y bloquear temporalmente el plato.
        # FOR UPDATE evita modificaciones concurrentes
        # sobre este registro durante la transacción.

        cursor.execute(
            """
            SELECT plato_id, nombre_plato, tipo, precio, disponible
            FROM platos
            WHERE plato_id = %s
            FOR UPDATE
            """,
            (plato_id,),
        )

        plato_actual = cursor.fetchone()

        if plato_actual is None:
            raise NotFoundError("Plato no encontrado.")

        # 7. Comprobar las referencias antes de cambiar el tipo.
        # Si la categoría no cambia, no es necesario comprobar
        # las referencias a los menús.

        if tipo is not None and tipo != plato_actual["tipo"]:
            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM menus
                WHERE entrante = %s
                   OR principal = %s
                   OR postre = %s
                   OR bebida = %s
                """,
                (plato_id, plato_id, plato_id, plato_id),
            )

            referencias = cursor.fetchone()["total"]

            if referencias > 0:
                raise ConflictError(
                    "No se puede cambiar el tipo de un plato referenciado por un menú."
                )

        # 8. Construir y ejecutar la sentencia UPDATE.
        # Los nombres de los campos están definidos en el código.
        # Los valores recibidos se pasan como parámetros SQL.

        sql = "UPDATE platos SET " + ", ".join(campos) + " WHERE plato_id = %s"

        parametros.append(plato_id)

        cursor.execute(sql, tuple(parametros))
        # 8.1. Desactivar automáticamente los menús afectados.
        #
        # REGLA DE NEGOCIO:
        # Un menú activo debe contener cuatro platos disponibles.
        # Si un plato deja de estar disponible, todos los menús
        # que lo incluyen deben desactivarse automáticamente.
        #
        # La recuperación de la disponibilidad de un plato
        # no implica la reactivación automática de sus menús.
        #
        # Ambas operaciones forman parte de la misma transacción
        # para garantizar la coherencia de los datos.

        if disponible == 0:
            cursor.execute(
                """
                UPDATE menus
                SET menu_activo = 0
                WHERE entrante = %s
                   OR principal = %s
                   OR postre = %s
                   OR bebida = %s
                """,
                (plato_id, plato_id, plato_id, plato_id),
            )

        # 9. Recuperar los datos actualizados.

        cursor.execute(
            """
            SELECT plato_id, nombre_plato, tipo, precio, disponible
            FROM platos
            WHERE plato_id = %s
            """,
            (plato_id,),
        )

        plato_actualizado = cursor.fetchone()

        # 10. Confirmar la transacción.

        conexion.commit()

        return plato_actualizado

    except (NotFoundError, ConflictError):
        # 11. Revertir la transacción ante un error de negocio.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 12. Revertir la transacción ante un error de MySQL.

        if conexion is not None:
            conexion.rollback()

        raise DatabaseError("No se ha podido actualizar el plato.") from e

    finally:
        # 13. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")


# ------------------------------------------------------------
# 01.05 — ELIMINACIÓN DE UN PLATO
# ------------------------------------------------------------


def eliminar_plato(plato_id):
    """
    Elimina físicamente un plato de la base de datos.

    PARÁMETROS:
        plato_id (int): identificador único del plato.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos completos del plato eliminado.

    REGLAS DE NEGOCIO:
        - Solo se permite eliminar platos que no estén
          referenciados por ningún menú.
        - No se permite eliminar un plato utilizado en
          un menú, aunque dicho menú esté inactivo.
        - La eliminación es física y definitiva.
        - Para suspender temporalmente la disponibilidad
          de un plato, utilizar:
              actualizar_plato(plato_id, disponible=0)
        - No se permite la eliminación en cascada de menús.

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: el plato no existe.
        ConflictError: el plato está referenciado por un menú.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: DELETE /platos/{plato_id}.
        Código HTTP recomendado en caso de éxito: 200.

    TRANSACCIONES:
        La consulta, la comprobación de referencias y la
        eliminación se realizan en la misma transacción.

        Si ocurre un error, se revierten los cambios
        no confirmados mediante rollback().
    """

    # 1. Validar el identificador recibido.

    if type(plato_id) is not int or plato_id <= 0:
        raise ValidationError("Identificador de plato no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión e iniciar una transacción.

        conexion = get_connection()
        conexion.start_transaction()
        cursor = conexion.cursor(dictionary=True)

        # 4. Consultar y bloquear el plato antes de eliminarlo.
        # Conservamos sus datos para devolverlos posteriormente.

        cursor.execute(
            """
            SELECT plato_id, nombre_plato, tipo, precio, disponible
            FROM platos
            WHERE plato_id = %s
            FOR UPDATE
            """,
            (plato_id,),
        )

        plato = cursor.fetchone()

        if plato is None:
            raise NotFoundError("Plato no encontrado.")

        # 5. Comprobar si el plato está referenciado por algún menú.
        # Se comprueban las cuatro posibles claves foráneas,
        # independientemente del estado activo del menú.

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM menus
            WHERE entrante = %s
               OR principal = %s
               OR postre = %s
               OR bebida = %s
            """,
            (plato_id, plato_id, plato_id, plato_id),
        )

        referencias = cursor.fetchone()["total"]

        if referencias > 0:
            raise ConflictError("No se puede eliminar un plato referenciado por un menú.")

        # 6. Eliminar físicamente el plato.

        cursor.execute(
            """
            DELETE FROM platos
            WHERE plato_id = %s
            """,
            (plato_id,),
        )

        # 7. Confirmar la transacción.

        conexion.commit()

        # 8. Devolver los datos del plato eliminado.

        return plato

    except (NotFoundError, ConflictError):
        # 9. Revertir la transacción ante un error de negocio.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 10. Revertir la transacción ante un error de MySQL.

        if conexion is not None:
            conexion.rollback()

        # El error 1451 indica que una clave foránea
        # impide eliminar el registro referenciado.

        if e.errno == 1451:
            raise ConflictError("No se puede eliminar un plato referenciado.") from e

        raise DatabaseError("No se ha podido eliminar el plato.") from e

    finally:
        # 11. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")
