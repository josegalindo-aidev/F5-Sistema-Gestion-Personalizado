import re

import mysql.connector

from restaurante.core.authentication import hash_password
from restaurante.core.exceptions import ConflictError, DatabaseError, NotFoundError, ValidationError
from restaurante.database.cleanup import limpiar_sin_interrumpir
from restaurante.database.connection import get_connection

# ============================================================
# MÓDULO 03 — GESTIÓN DE CLIENTES
# ============================================================
#
# REGLAS GENERALES DEL MÓDULO:
# - Cada cliente debe disponer de una cuenta de usuario.
# - El registro del cliente y de su usuario debe realizarse
#   dentro de una misma transacción.
# - Es obligatorio iniciar sesión para realizar pedidos.
# - El nombre y el apellido son obligatorios.
# - El teléfono es opcional.
# - El correo electrónico es único y se almacena en usuarios.
# - Las consultas incluyen el correo electrónico mediante JOIN.
# - Nunca se devuelve el password_hash en las consultas
#   de clientes.
# - Se debe proteger el historial de pedidos de cada cliente.
#
# ============================================================


# ------------------------------------------------------------
# 03.01 — CONSULTA GENERAL DE CLIENTES
# ------------------------------------------------------------


def ver_clientes(nombre=None, apellido=None, limit=10, offset=0):
    """
    Consulta los clientes registrados con filtros opcionales
    y paginación.

    PARÁMETROS:
        nombre (str): filtro parcial por nombre.
        apellido (str): filtro parcial por apellido.

        Los filtros con valor None no se aplican.

        limit (int): número máximo de registros por consulta.
            Valor por defecto: 10.
            Rango permitido: 1 a 100.

        offset (int): número de registros que se deben omitir.
            Valor por defecto: 0.

    RETORNO:
        dict:
            total: número total de clientes filtrados.
            limit: límite solicitado.
            offset: desplazamiento solicitado.
            datos: lista de clientes.

        Cada cliente contiene:
            - cliente_id
            - nombre
            - apellido
            - telefono
            - email

        Si no existen resultados, datos será una lista vacía.

    EXCEPCIONES:
        ValidationError: parámetros no válidos.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /clientes.

        Se mantiene la estructura de paginación utilizada
        en ver_platos() y ver_menus().

    SEGURIDAD:
        No se consulta ni se devuelve el password_hash.
        El acceso a los datos personales debe restringirse
        a usuarios debidamente autorizados.

        El control de permisos se integrará posteriormente
        con el sistema de autenticación y autorización.
    """

    # 1. Validar los filtros de búsqueda.

    for campo, valor in (("nombre", nombre), ("apellido", apellido)):
        if valor is not None:
            if not isinstance(valor, str):
                raise ValidationError(f"El filtro {campo} debe ser un texto.")

            if not valor.strip() or len(valor.strip()) > 100:
                raise ValidationError(f"El filtro {campo} no es válido.")

    # 2. Validar los parámetros de paginación.

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValidationError("El límite debe estar entre 1 y 100.")

    if type(offset) is not int or offset < 0:
        raise ValidationError("El offset debe ser un entero no negativo.")

    # 3. Construir los filtros dinámicos.
    #
    # LIKE permite realizar búsquedas parciales.
    # Los valores se pasan mediante parámetros SQL
    # para evitar la inyección SQL.

    condiciones = []
    parametros = []

    if nombre is not None:
        condiciones.append("c.nombre LIKE %s")
        parametros.append(f"%{nombre.strip()}%")

    if apellido is not None:
        condiciones.append("c.apellido LIKE %s")
        parametros.append(f"%{apellido.strip()}%")

    where = ""

    if condiciones:
        where = " WHERE " + " AND ".join(condiciones)

    # 4. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 5. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 6. Definir la relación entre clientes y usuarios.
        #
        # INNER JOIN permite consultar únicamente clientes
        # que disponen de una cuenta de usuario asociada.
        #
        # c = clientes
        # u = usuarios

        relacion = """
            FROM clientes c
            JOIN usuarios u
                ON c.cliente_id = u.cliente_id
        """

        # 7. Contar los clientes que cumplen los filtros.
        # No se aplica paginación a esta consulta.

        sql_total = "SELECT COUNT(*) AS total " + relacion + where

        cursor.execute(sql_total, tuple(parametros))

        total = cursor.fetchone()["total"]

        # 8. Consultar los datos de la página solicitada.
        #
        # Se seleccionan explícitamente los campos permitidos.
        # No se incluye el campo password_hash.

        sql_datos = (
            """
            SELECT
                c.cliente_id,
                c.nombre,
                c.apellido,
                c.telefono,
                u.email
        """
            + relacion
            + where
            + """
            ORDER BY c.cliente_id
            LIMIT %s OFFSET %s
        """
        )

        cursor.execute(sql_datos, tuple(parametros + [limit, offset]))

        clientes = cursor.fetchall()

        # 9. Devolver los datos y la información de paginación.
        # Se mantiene el contrato común de consultas generales.

        return {"total": total, "limit": limit, "offset": offset, "datos": clientes}

    except mysql.connector.Error as e:
        # 10. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se han podido consultar los clientes.") from e

    finally:
        # 11. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 03.02 — CONSULTA INDIVIDUAL DE UN CLIENTE
# ------------------------------------------------------------


def ver_cliente(cliente_id):
    """
    Consulta un cliente específico mediante su clave primaria,
    incluyendo el correo electrónico de su cuenta de usuario.

    PARÁMETROS:
        cliente_id (int): identificador único del cliente.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos del cliente.
            - cliente_id
            - nombre
            - apellido
            - telefono
            - email

    REGLAS DE NEGOCIO:
        - Cada cliente debe tener una cuenta de usuario.
        - El correo electrónico se almacena en usuarios.
        - El teléfono es opcional y puede ser None.
        - La consulta no modifica ningún dato.

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: cliente registrado no encontrado.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /clientes/{cliente_id}.
        Código HTTP recomendado en caso de éxito: 200.

        Se mantiene la misma estructura de datos que
        en ver_clientes(), sin información de paginación.

    SEGURIDAD:
        No se consulta ni se devuelve el password_hash.

        El acceso a los datos personales debe limitarse
        al propio cliente o al personal autorizado.

        El control de identidad y permisos se implementará
        posteriormente en el sistema de autenticación
        y autorización.
    """

    # 1. Validar el identificador recibido.

    if type(cliente_id) is not int or cliente_id <= 0:
        raise ValidationError("Identificador de cliente no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 4. Consultar los datos del cliente y su email.
        #
        # INNER JOIN garantiza que el resultado corresponde
        # a un cliente con una cuenta de usuario asociada.
        #
        # Se seleccionan únicamente los campos necesarios
        # y se excluye expresamente el password_hash.

        sql = """
            SELECT
                c.cliente_id,
                c.nombre,
                c.apellido,
                c.telefono,
                u.email
            FROM clientes c
            JOIN usuarios u
                ON c.cliente_id = u.cliente_id
            WHERE c.cliente_id = %s
        """

        cursor.execute(sql, (cliente_id,))

        # 5. Recuperar un único registro.

        cliente = cursor.fetchone()

        # 6. Comprobar si existe el cliente registrado.

        if cliente is None:
            raise NotFoundError("Cliente no encontrado.")

        # 7. Devolver los datos del cliente.

        return cliente

    except mysql.connector.Error as e:
        # 8. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se ha podido consultar el cliente.") from e

    finally:
        # 9. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 03.03 — REGISTRO DE UN CLIENTE
# ------------------------------------------------------------


def registrar_cliente(nombre, apellido, email, password, telefono=None):
    """
    Registra un cliente y crea su cuenta de usuario asociada.

    PARÁMETROS:
        nombre (str): nombre del cliente.
            Obligatorio, máximo 100 caracteres.

        apellido (str): apellido del cliente.
            Obligatorio, máximo 100 caracteres.

        email (str): correo electrónico de la cuenta.
            Obligatorio, único, máximo 254 caracteres.

        password (str): contraseña original del usuario.
            Longitud permitida: entre 15 y 128 caracteres.

        telefono (str): teléfono del cliente.
            Opcional, máximo 20 caracteres.
            Valor por defecto: None.

    RETORNO:
        dict: datos completos del cliente registrado.
            - cliente_id
            - nombre
            - apellido
            - telefono
            - email

        Nunca se devuelve la contraseña original
        ni el password_hash.

    REGLAS DE NEGOCIO:
        - No se permite registrar un cliente sin crear
          simultáneamente su cuenta de usuario.
        - Cada cliente tiene una única cuenta de usuario.
        - El correo electrónico debe ser único.
        - El rol cliente se asigna automáticamente.
        - El usuario no puede seleccionar su propio rol.
        - empleado_id debe ser NULL para un usuario cliente.
        - Se permite la existencia de clientes con el mismo
          nombre y apellido.

    SEGURIDAD:
        La contraseña se transforma mediante hash_password()
        del módulo backend.authentication.

        Se utiliza Argon2id y nunca se almacena la contraseña
        original en la base de datos.

    EXCEPCIONES:
        ValidationError: datos de entrada no válidos.
        ConflictError: correo electrónico duplicado.
        DatabaseError: error interno de MySQL o configuración
            incorrecta de los roles del sistema.

    INTEGRACIÓN CON API:
        Endpoint recomendado: POST /clientes/registro.
        Código HTTP recomendado en caso de éxito: 201.

        La API debe llamar a esta función sin realizar
        directamente los INSERT de clientes y usuarios.

    TRANSACCIONES:
        La creación del cliente y de su cuenta de usuario
        se realiza dentro de una misma transacción.

        Si alguna operación falla, se ejecuta rollback()
        para evitar clientes sin cuenta de usuario.
    """

    # 1. Validar y normalizar el nombre y el apellido.

    for campo, valor in (("nombre", nombre), ("apellido", apellido)):
        if not isinstance(valor, str):
            raise ValidationError(f"El campo {campo} debe ser un texto.")

        if not valor.strip() or len(valor.strip()) > 100:
            raise ValidationError(f"El campo {campo} debe contener entre 1 y 100 caracteres.")

    nombre = nombre.strip()
    apellido = apellido.strip()

    # 2. Validar y normalizar el correo electrónico.
    # Se realiza una comprobación básica de su formato.
    # Esta validación no garantiza que el correo exista.

    if not isinstance(email, str):
        raise ValidationError("El correo electrónico debe ser un texto.")

    email = email.strip().lower()

    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValidationError("Correo electrónico no válido.")

    # 3. Validar la contraseña.
    # No se modifica la contraseña original mediante strip().

    if not isinstance(password, str):
        raise ValidationError("La contraseña debe ser un texto.")

    if not password.strip() or not 15 <= len(password) <= 128:
        raise ValidationError("La contraseña debe contener entre 15 y 128 caracteres.")

    # 4. Validar el teléfono opcional.
    # Se almacena como texto para conservar prefijos
    # internacionales y posibles ceros iniciales.

    if telefono is not None:
        if not isinstance(telefono, str):
            raise ValidationError("El teléfono debe ser un texto.")

        telefono = telefono.strip()

        if len(telefono) > 20:
            raise ValidationError("El teléfono no puede superar 20 caracteres.")

        if not telefono:
            telefono = None

    # 5. Generar el hash antes de iniciar la transacción.
    # Así se evita mantener una conexión abierta durante
    # el proceso de hashing de la contraseña.

    password_hash = hash_password(password)

    # 6. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 7. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()
        conexion.start_transaction()
        cursor = conexion.cursor(dictionary=True)

        # 8. Obtener el identificador del rol cliente.
        #
        # No se utiliza un rol_id fijo, ya que el identificador
        # puede variar entre diferentes bases de datos.
        #
        # El rol debe existir previamente en seed.sql.

        cursor.execute(
            """
            SELECT rol_id
            FROM roles
            WHERE tipo_roles = %s
            """,
            ("cliente",),
        )

        rol = cursor.fetchone()

        if rol is None:
            raise DatabaseError("El rol cliente no está configurado.")

        rol_id = rol["rol_id"]

        # 9. Comprobar si el correo electrónico ya existe.

        cursor.execute(
            """
            SELECT usuario_id
            FROM usuarios
            WHERE email = %s
            """,
            (email,),
        )

        if cursor.fetchone() is not None:
            raise ConflictError("El correo electrónico ya está registrado.")

        # 10. Crear el registro del cliente.

        cursor.execute(
            """
            INSERT INTO clientes (
                nombre,
                apellido,
                telefono
            )
            VALUES (%s, %s, %s)
            """,
            (nombre, apellido, telefono),
        )

        # 11. Recuperar el cliente_id generado automáticamente.

        cliente_id = cursor.lastrowid

        # 12. Crear la cuenta de usuario asociada.
        #
        # empleado_id se establece en NULL para respetar
        # la restricción XOR de la tabla usuarios.

        cursor.execute(
            """
            INSERT INTO usuarios (
                email,
                password_hash,
                rol_id,
                empleado_id,
                cliente_id
            )
            VALUES (%s, %s, %s, NULL, %s)
            """,
            (email, password_hash, rol_id, cliente_id),
        )

        # 13. Confirmar ambas operaciones.
        # No se realiza commit después del primer INSERT.

        conexion.commit()

        # 14. Devolver únicamente los datos públicos
        # del cliente, sin información de autenticación.

        return {
            "cliente_id": cliente_id,
            "nombre": nombre,
            "apellido": apellido,
            "telefono": telefono,
            "email": email,
        }

    except (ConflictError, DatabaseError):
        # 15. Revertir los cambios ante errores controlados.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 16. Revertir los cambios ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        # El error 1062 corresponde a una clave duplicada.
        # La restricción UNIQUE ofrece una protección adicional
        # frente a registros concurrentes.

        if e.errno == 1062:
            raise ConflictError("Ya existe un usuario con esos datos.") from e

        raise DatabaseError("No se ha podido registrar el cliente.") from e

    finally:
        # 17. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")


# ------------------------------------------------------------
# 03.04 — ACTUALIZACIÓN DE LOS DATOS DE UN CLIENTE
# ------------------------------------------------------------


def actualizar_cliente(cliente_id, nombre=None, apellido=None, telefono=None, email=None):
    """
    Actualiza parcialmente los datos personales de un cliente
    y el correo electrónico de su cuenta de usuario.

    PARÁMETROS:
        cliente_id (int): identificador único del cliente.

        nombre (str): nuevo nombre, máximo 100 caracteres.

        apellido (str): nuevo apellido, máximo 100 caracteres.

        telefono (str): nuevo teléfono, máximo 20 caracteres.
            None: conservar el valor existente.
            "": eliminar el teléfono y almacenar NULL.

        email (str): nuevo correo electrónico.
            Debe ser único y tener un máximo de 254 caracteres.

    RETORNO:
        dict: datos actualizados del cliente.
            - cliente_id
            - nombre
            - apellido
            - telefono
            - email

    REGLAS DE NEGOCIO:
        - Solo se modifican los campos proporcionados.
        - Debe proporcionarse al menos un campo a modificar.
        - El correo electrónico debe ser único.
        - No se permite modificar el identificador del cliente.
        - No se permite modificar la contraseña ni el rol.
        - La modificación de la contraseña corresponde
          al módulo de autenticación.

    EXCEPCIONES:
        ValidationError: datos de entrada no válidos.
        NotFoundError: cliente registrado no encontrado.
        ConflictError: correo electrónico duplicado.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: PATCH /clientes/{cliente_id}.
        Código HTTP recomendado en caso de éxito: 200.

        La API realiza una única llamada a esta función,
        independientemente de las tablas afectadas.

    TRANSACCIONES:
        Las modificaciones de clientes y usuarios se realizan
        dentro de una misma transacción.

        Si alguna operación falla, se revierten todos
        los cambios mediante rollback().

    SEGURIDAD:
        No se consulta ni se devuelve el password_hash.

        El control de identidad y permisos deberá realizarse
        antes de autorizar esta operación.

        La modificación del correo electrónico podrá requerir
        posteriormente una verificación adicional de identidad.
    """

    # 1. Validar el identificador del cliente.

    if type(cliente_id) is not int or cliente_id <= 0:
        raise ValidationError("Identificador de cliente no válido.")

    # 2. Comprobar que se ha proporcionado algún campo.

    if all(valor is None for valor in (nombre, apellido, telefono, email)):
        raise ValidationError("Debe proporcionar algún campo para actualizar.")

    # 3. Preparar los campos de la tabla clientes.

    campos_cliente = []
    valores_cliente = []

    # 4. Validar el nombre y el apellido.

    for campo, valor in (("nombre", nombre), ("apellido", apellido)):
        if valor is not None:
            if not isinstance(valor, str) or not valor.strip() or len(valor.strip()) > 100:
                raise ValidationError(f"El campo {campo} debe contener entre 1 y 100 caracteres.")

            campos_cliente.append(f"{campo} = %s")
            valores_cliente.append(valor.strip())

    # 5. Validar el teléfono.
    #
    # None significa que no se modifica el teléfono.
    # Una cadena vacía permite eliminar el teléfono.

    if telefono is not None:
        if not isinstance(telefono, str):
            raise ValidationError("El teléfono debe ser un texto.")

        telefono = telefono.strip()

        if len(telefono) > 20:
            raise ValidationError("El teléfono no puede superar 20 caracteres.")

        campos_cliente.append("telefono = %s")
        valores_cliente.append(telefono or None)

    # 6. Validar y normalizar el correo electrónico.

    if email is not None:
        if not isinstance(email, str):
            raise ValidationError("El correo electrónico debe ser un texto.")

        email = email.strip().lower()

        if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValidationError("Correo electrónico no válido.")

    # 7. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 8. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()
        conexion.start_transaction()
        cursor = conexion.cursor(dictionary=True)

        # 9. Comprobar la existencia del cliente registrado.
        #
        # FOR UPDATE bloquea los registros seleccionados
        # durante la transacción para evitar modificaciones
        # concurrentes sobre los mismos datos.

        cursor.execute(
            """
            SELECT
                c.cliente_id,
                u.usuario_id,
                u.email
            FROM clientes c
            JOIN usuarios u
                ON c.cliente_id = u.cliente_id
            WHERE c.cliente_id = %s
            FOR UPDATE
            """,
            (cliente_id,),
        )

        cliente = cursor.fetchone()

        if cliente is None:
            raise NotFoundError("Cliente no encontrado.")

        usuario_id = cliente["usuario_id"]

        # 10. Actualizar los campos de la tabla clientes.
        #
        # Los nombres de los campos proceden exclusivamente
        # de una lista controlada por el Backend.
        # Los valores se transmiten mediante parámetros.

        if campos_cliente:
            sql_cliente = (
                "UPDATE clientes SET " + ", ".join(campos_cliente) + " WHERE cliente_id = %s"
            )

            valores_cliente.append(cliente_id)

            cursor.execute(sql_cliente, tuple(valores_cliente))

        # 11. Actualizar el correo electrónico si se solicita.
        #
        # La restricción UNIQUE de usuarios.email impide
        # que dos usuarios tengan el mismo correo electrónico.
        #
        # Si el UPDATE falla por duplicidad, también se
        # revierten las modificaciones de la tabla clientes.

        if email is not None:
            cursor.execute(
                """
                UPDATE usuarios
                SET email = %s
                WHERE usuario_id = %s
                """,
                (email, usuario_id),
            )

        # 12. Recuperar los datos actualizados.
        #
        # La consulta utiliza la misma conexión para acceder
        # a los cambios realizados en esta transacción.

        cursor.execute(
            """
            SELECT
                c.cliente_id,
                c.nombre,
                c.apellido,
                c.telefono,
                u.email
            FROM clientes c
            JOIN usuarios u
                ON c.cliente_id = u.cliente_id
            WHERE c.cliente_id = %s
            """,
            (cliente_id,),
        )

        cliente_actualizado = cursor.fetchone()

        # 13. Confirmar todos los cambios.

        conexion.commit()

        # 14. Devolver los datos actualizados.

        return cliente_actualizado

    except NotFoundError:
        # 15. Revertir los cambios ante errores controlados.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 16. Revertir todos los cambios ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        # El error 1062 corresponde a una clave duplicada.

        if e.errno == 1062:
            raise ConflictError("El correo electrónico ya está registrado.") from e

        raise DatabaseError("No se ha podido actualizar el cliente.") from e

    finally:
        # 17. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")


# ------------------------------------------------------------
# 03.05 — ELIMINACIÓN CONDICIONADA DE UN CLIENTE
# ------------------------------------------------------------


def eliminar_cliente(cliente_id):
    """
    Elimina físicamente un cliente y su cuenta de usuario
    siempre que no tenga pedidos asociados.

    PARÁMETROS:
        cliente_id (int): identificador único del cliente.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos del cliente eliminado.
            - cliente_id
            - nombre
            - apellido
            - telefono
            - email

    REGLAS DE NEGOCIO:
        - Solo se permite eliminar clientes sin pedidos.
        - No se eliminan pedidos ni pagos históricos.
        - Se elimina también la cuenta de usuario asociada.
        - El correo electrónico queda disponible para
          un futuro registro.
        - La eliminación es física e irreversible mediante
          las operaciones normales de la aplicación.
        - No se contempla la desactivación de cuentas
          en el alcance actual del proyecto.

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: cliente registrado no encontrado.
        ConflictError: cliente con pedidos asociados.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: DELETE /clientes/{cliente_id}.
        Código HTTP recomendado en caso de éxito: 200.

        En caso de existir pedidos asociados, la API deberá
        comunicar el conflicto mediante HTTP 409.

    TRANSACCIONES:
        La eliminación del usuario y del cliente se realiza
        dentro de una misma transacción.

        Si alguna operación falla, se revierten todos
        los cambios mediante rollback().

    SEGURIDAD:
        No se consulta ni se devuelve el password_hash.

        La operación deberá estar protegida mediante
        autenticación y autorización.

        La gestión de tokens asociados a cuentas eliminadas
        se contemplará durante la implementación de JWT.
    """

    # 1. Validar el identificador del cliente.

    if type(cliente_id) is not int or cliente_id <= 0:
        raise ValidationError("Identificador de cliente no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()
        conexion.start_transaction()
        cursor = conexion.cursor(dictionary=True)

        # 4. Consultar y bloquear el cliente y su usuario.
        #
        # Se recuperan los datos antes de eliminar los
        # registros para poder devolverlos posteriormente.
        #
        # FOR UPDATE protege los registros frente a
        # modificaciones concurrentes durante la transacción.

        cursor.execute(
            """
            SELECT
                c.cliente_id,
                c.nombre,
                c.apellido,
                c.telefono,
                u.usuario_id,
                u.email
            FROM clientes c
            JOIN usuarios u
                ON c.cliente_id = u.cliente_id
            WHERE c.cliente_id = %s
            FOR UPDATE
            """,
            (cliente_id,),
        )

        cliente = cursor.fetchone()

        if cliente is None:
            raise NotFoundError("Cliente no encontrado.")

        usuario_id = cliente["usuario_id"]

        # 5. Comprobar si existen pedidos asociados.
        #
        # Basta con encontrar un único pedido para impedir
        # la eliminación del cliente.
        #
        # Esta restricción se aplica independientemente
        # del estado del pedido.

        cursor.execute(
            """
            SELECT pedido_id
            FROM pedidos
            WHERE cliente_id = %s
            LIMIT 1
            FOR UPDATE
            """,
            (cliente_id,),
        )

        if cursor.fetchone() is not None:
            raise ConflictError("No se puede eliminar un cliente con pedidos asociados.")

        # 6. Eliminar primero la cuenta de usuario.
        #
        # usuarios.cliente_id es una clave foránea que
        # referencia a clientes.cliente_id.
        #
        # Por integridad referencial, debe eliminarse
        # primero el registro dependiente.

        cursor.execute(
            """
            DELETE FROM usuarios
            WHERE usuario_id = %s
            """,
            (usuario_id,),
        )

        # 7. Eliminar el registro del cliente.

        cursor.execute(
            """
            DELETE FROM clientes
            WHERE cliente_id = %s
            """,
            (cliente_id,),
        )

        # 8. Preparar los datos que se devolverán.
        #
        # Se excluye usuario_id para mantener la misma
        # estructura utilizada por las demás funciones
        # del módulo de clientes.

        cliente_eliminado = {
            "cliente_id": cliente["cliente_id"],
            "nombre": cliente["nombre"],
            "apellido": cliente["apellido"],
            "telefono": cliente["telefono"],
            "email": cliente["email"],
        }

        # 9. Confirmar ambas eliminaciones.

        conexion.commit()

        # 10. Devolver los datos del cliente eliminado.

        return cliente_eliminado

    except (NotFoundError, ConflictError):
        # 11. Revertir los cambios ante errores controlados.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 12. Revertir los cambios ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        # El error 1451 indica que existe una referencia
        # mediante una clave foránea que impide eliminar
        # el registro.
        #
        # La base de datos proporciona una protección
        # adicional de la integridad referencial.

        if e.errno == 1451:
            raise ConflictError(
                "No se puede eliminar el cliente porque tiene registros asociados."
            ) from e

        raise DatabaseError("No se ha podido eliminar el cliente.") from e

    finally:
        # 13. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")
