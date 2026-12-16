import re

import mysql.connector

from restaurante.core.authentication import hash_password
from restaurante.core.exceptions import ConflictError, DatabaseError, NotFoundError, ValidationError
from restaurante.database.cleanup import limpiar_sin_interrumpir
from restaurante.database.connection import get_connection

# ============================================================
# MÓDULO 04 — GESTIÓN DE EMPLEADOS
# ============================================================
#
# OBJETIVO:
# Gestionar los datos personales y las cuentas de usuario
# asociadas a los empleados del restaurante.
#
# REGLAS GENERALES:
# - Cada empleado debe disponer de una cuenta de usuario.
# - Un empleado puede tener el rol empleado o admin.
# - El administrador es un empleado con permisos adicionales.
# - El registro de empleados requiere autorización de admin.
# - No se permite eliminar empleados con pedidos asociados.
# - No se contempla la desactivación de cuentas.
# - Nunca se devuelve el password_hash.
#
# ============================================================


# ------------------------------------------------------------
# 04.01 — CONSULTA GENERAL DE EMPLEADOS
# ------------------------------------------------------------


def ver_empleados(nombre=None, apellido=None, rol=None, limit=10, offset=0):
    """
    Consulta los empleados registrados en el sistema,
    incluyendo sus correos electrónicos y roles.

    PARÁMETROS:
        nombre (str): filtro opcional por nombre.
        apellido (str): filtro opcional por apellido.
        rol (str): filtro opcional por rol.
            Valores permitidos: empleado, admin.
        limit (int): número máximo de registros.
            Entre 1 y 100.
        offset (int): número de registros a omitir.
            Mayor o igual que cero.

    RETORNO:
        dict:
            - total: número total de registros filtrados.
            - limit: límite solicitado.
            - offset: desplazamiento solicitado.
            - datos: lista de empleados.

        Cada empleado contiene:
            - empleado_id
            - nombre
            - apellido
            - telefono
            - email
            - rol

    REGLAS DE NEGOCIO:
        - Se incluyen empleados y administradores.
        - Los filtros pueden combinarse.
        - La ausencia de resultados devuelve una lista vacía.
        - No se modifica ningún dato.

    EXCEPCIONES:
        ValidationError: parámetros no válidos.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /empleados.
        Código HTTP recomendado: 200.

    SEGURIDAD:
        No se consulta ni se devuelve el password_hash.
        La consulta general deberá estar restringida
        al personal autorizado.
    """

    # 1. Validar los parámetros de paginación.

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValidationError("El límite debe estar entre 1 y 100.")

    if type(offset) is not int or offset < 0:
        raise ValidationError("El desplazamiento no puede ser negativo.")

    # 2. Preparar las condiciones de filtrado.

    condiciones = ["r.tipo_roles IN ('empleado', 'admin')"]

    parametros = []

    # 3. Validar los filtros por nombre y apellido.

    for campo, valor in (("nombre", nombre), ("apellido", apellido)):
        if valor is not None:
            if not isinstance(valor, str) or not valor.strip() or len(valor.strip()) > 100:
                raise ValidationError(f"Filtro {campo} no válido.")

            condiciones.append(f"e.{campo} LIKE %s")
            parametros.append(f"%{valor.strip()}%")

    # 4. Validar el filtro por rol.

    if rol is not None:
        if rol not in ("empleado", "admin"):
            raise ValidationError("El rol debe ser empleado o admin.")

        condiciones.append("r.tipo_roles = %s")
        parametros.append(rol)

    # 5. Construir la relación entre las tres tablas.

    relacion = """
        FROM empleados e
        JOIN usuarios u
            ON e.empleado_id = u.empleado_id
        JOIN roles r
            ON u.rol_id = r.rol_id
    """

    where = " WHERE " + " AND ".join(condiciones)

    # 6. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 7. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 8. Obtener el total de registros filtrados
        # antes de aplicar la paginación.

        sql_total = "SELECT COUNT(*) AS total " + relacion + where

        cursor.execute(sql_total, tuple(parametros))

        total = cursor.fetchone()["total"]

        # 9. Consultar los empleados.
        #
        # Se utiliza un alias para devolver tipo_roles
        # con el nombre simplificado rol.

        sql = """
            SELECT
                e.empleado_id,
                e.nombre,
                e.apellido,
                e.telefono,
                u.email,
                r.tipo_roles AS rol
        """

        sql += relacion + where

        sql += """
            ORDER BY e.empleado_id
            LIMIT %s OFFSET %s
        """

        cursor.execute(sql, tuple(parametros + [limit, offset]))

        empleados = cursor.fetchall()

        # 10. Devolver los datos y la paginación.

        return {"total": total, "limit": limit, "offset": offset, "datos": empleados}

    except mysql.connector.Error as e:
        # 11. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se han podido consultar los empleados.") from e

    finally:
        # 12. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 04.02 — CONSULTA INDIVIDUAL DE UN EMPLEADO
# ------------------------------------------------------------


def ver_empleado(empleado_id):
    """
    Consulta un empleado específico mediante su clave primaria,
    incluyendo el correo electrónico y el rol de su usuario.

    PARÁMETROS:
        empleado_id (int): identificador único del empleado.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos del empleado.
            - empleado_id
            - nombre
            - apellido
            - telefono
            - email
            - rol

    REGLAS DE NEGOCIO:
        - Cada empleado debe tener una cuenta de usuario.
        - El rol debe ser empleado o admin.
        - El administrador también pertenece a empleados.
        - El teléfono es opcional y puede ser None.
        - La consulta no modifica ningún dato.

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: empleado registrado no encontrado.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /empleados/{empleado_id}.
        Código HTTP recomendado en caso de éxito: 200.

        Se mantiene la misma estructura de datos que
        en ver_empleados(), sin información de paginación.

    SEGURIDAD:
        No se consulta ni se devuelve el password_hash.

        El acceso a los datos personales deberá limitarse
        al propio empleado o al personal autorizado.

        El control de identidad y permisos se implementará
        posteriormente en el sistema de autenticación
        y autorización.
    """

    # 1. Validar el identificador recibido.

    if type(empleado_id) is not int or empleado_id <= 0:
        raise ValidationError("Identificador de empleado no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 4. Consultar los datos del empleado mediante
        # la relación entre empleados, usuarios y roles.
        #
        # Se incluyen únicamente los roles permitidos
        # para un empleado: empleado y admin.

        sql = """
            SELECT
                e.empleado_id,
                e.nombre,
                e.apellido,
                e.telefono,
                u.email,
                r.tipo_roles AS rol
            FROM empleados e
            JOIN usuarios u
                ON e.empleado_id = u.empleado_id
            JOIN roles r
                ON u.rol_id = r.rol_id
            WHERE e.empleado_id = %s
                AND r.tipo_roles IN ('empleado', 'admin')
        """

        cursor.execute(sql, (empleado_id,))

        # 5. Recuperar un único registro.

        empleado = cursor.fetchone()

        # 6. Comprobar si existe el empleado registrado.

        if empleado is None:
            raise NotFoundError("Empleado no encontrado.")

        # 7. Devolver los datos del empleado.

        return empleado

    except mysql.connector.Error as e:
        # 8. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se ha podido consultar el empleado.") from e

    finally:
        # 9. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 04.03 — REGISTRO DE UN EMPLEADO
# ------------------------------------------------------------


def registrar_empleado(nombre, apellido, email, password, telefono=None, rol="empleado"):
    """
    Registra un empleado y crea su cuenta de usuario asociada.

    PARÁMETROS:
        nombre (str): nombre del empleado.
            Obligatorio, máximo 100 caracteres.

        apellido (str): apellido del empleado.
            Obligatorio, máximo 100 caracteres.

        email (str): correo electrónico de la cuenta.
            Obligatorio, único, máximo 254 caracteres.

        password (str): contraseña original del usuario.
            Longitud permitida: entre 15 y 128 caracteres.

        telefono (str): teléfono opcional.
            Máximo 20 caracteres. Valor por defecto: None.

        rol (str): rol asignado al empleado.
            Valores permitidos: empleado, admin.
            Valor por defecto: empleado.

    RETORNO:
        dict: datos del empleado registrado.
            - empleado_id
            - nombre
            - apellido
            - telefono
            - email
            - rol

    REGLAS DE NEGOCIO:
        - Cada empleado debe tener una cuenta de usuario.
        - Un empleado puede tener el rol empleado o admin.
        - El administrador es un empleado con permisos
          adicionales.
        - No se permite asignar el rol cliente.
        - El correo electrónico debe ser único en todo
          el sistema, incluyendo clientes y empleados.
        - cliente_id debe ser NULL para estos usuarios.
        - El registro de empleados requiere autorización
          de un administrador.

    SEGURIDAD:
        La contraseña se transforma mediante Argon2id.
        Nunca se almacena ni se devuelve en texto plano.

        La autorización deberá comprobarse antes de llamar
        a esta función desde la API.

        El primer administrador se creará mediante un
        script de inicialización independiente, ejecutado
        por personal autorizado.

    EXCEPCIONES:
        ValidationError: datos de entrada no válidos.
        ConflictError: correo electrónico duplicado.
        DatabaseError: error interno de MySQL o rol
            no configurado.

    INTEGRACIÓN CON API:
        Endpoint recomendado: POST /empleados.
        Código HTTP recomendado en caso de éxito: 201.
        Acceso reservado a administradores.

    TRANSACCIONES:
        La creación del empleado y de su cuenta de usuario
        se realiza dentro de una misma transacción.

        Si alguna operación falla, se ejecuta rollback()
        para evitar empleados sin cuenta de usuario.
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

    if not isinstance(email, str):
        raise ValidationError("El correo electrónico debe ser un texto.")

    email = email.strip().lower()

    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValidationError("Correo electrónico no válido.")

    # 3. Validar la contraseña.
    # No se modifica la contraseña original.

    if not isinstance(password, str):
        raise ValidationError("La contraseña debe ser un texto.")

    if not password.strip() or not 15 <= len(password) <= 128:
        raise ValidationError("La contraseña debe contener entre 15 y 128 caracteres.")

    # 4. Validar el teléfono opcional.

    if telefono is not None:
        if not isinstance(telefono, str):
            raise ValidationError("El teléfono debe ser un texto.")

        telefono = telefono.strip()

        if len(telefono) > 20:
            raise ValidationError("El teléfono no puede superar 20 caracteres.")

        if not telefono:
            telefono = None

    # 5. Validar el rol solicitado.
    #
    # Un empleado puede ser empleado o admin,
    # pero nunca puede tener el rol cliente.

    if rol not in ("empleado", "admin"):
        raise ValidationError("El rol debe ser empleado o admin.")

    # 6. Generar el hash antes de iniciar la transacción.

    password_hash = hash_password(password)

    # 7. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 8. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()
        conexion.start_transaction()
        cursor = conexion.cursor(dictionary=True)

        # 9. Obtener dinámicamente el identificador del rol.
        #
        # No se utilizan identificadores fijos para distinguir
        # empleados y administradores.

        cursor.execute(
            """
            SELECT rol_id
            FROM roles
            WHERE tipo_roles = %s
            """,
            (rol,),
        )

        rol_encontrado = cursor.fetchone()

        if rol_encontrado is None:
            raise DatabaseError("El rol solicitado no está configurado.")

        rol_id = rol_encontrado["rol_id"]

        # 10. Comprobar si el correo electrónico ya existe.
        #
        # La búsqueda se realiza sobre todos los usuarios,
        # independientemente de su rol.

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

        # 11. Crear el registro del empleado.

        cursor.execute(
            """
            INSERT INTO empleados (
                nombre,
                apellido,
                telefono
            )
            VALUES (%s, %s, %s)
            """,
            (nombre, apellido, telefono),
        )

        # 12. Recuperar el empleado_id generado.

        empleado_id = cursor.lastrowid

        # 13. Crear la cuenta de usuario asociada.
        #
        # cliente_id se establece en NULL para respetar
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
            VALUES (%s, %s, %s, %s, NULL)
            """,
            (email, password_hash, rol_id, empleado_id),
        )

        # 14. Confirmar ambas operaciones.

        conexion.commit()

        # 15. Devolver los datos del empleado registrado.
        # Se excluye toda información relativa a la contraseña.

        return {
            "empleado_id": empleado_id,
            "nombre": nombre,
            "apellido": apellido,
            "telefono": telefono,
            "email": email,
            "rol": rol,
        }

    except (ConflictError, DatabaseError):
        # 16. Revertir los cambios ante errores controlados.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 17. Revertir los cambios ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        # El error 1062 corresponde a una clave duplicada.

        if e.errno == 1062:
            raise ConflictError("Ya existe un usuario con esos datos.") from e

        raise DatabaseError("No se ha podido registrar el empleado.") from e

    finally:
        # 18. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")


# ------------------------------------------------------------
# 04.04 — ACTUALIZACIÓN DE LOS DATOS DE UN EMPLEADO
# ------------------------------------------------------------


def actualizar_empleado(empleado_id, nombre=None, apellido=None, telefono=None, email=None):
    """
    Actualiza parcialmente los datos personales de un empleado
    y el correo electrónico de su cuenta de usuario.

    PARÁMETROS:
        empleado_id (int): identificador único del empleado.

        nombre (str): nuevo nombre, máximo 100 caracteres.

        apellido (str): nuevo apellido, máximo 100 caracteres.

        telefono (str): nuevo teléfono, máximo 20 caracteres.
            None: conservar el valor existente.
            "": eliminar el teléfono y almacenar NULL.

        email (str): nuevo correo electrónico.
            Debe ser único y tener un máximo de 254 caracteres.

    RETORNO:
        dict: datos actualizados del empleado.
            - empleado_id
            - nombre
            - apellido
            - telefono
            - email
            - rol

    REGLAS DE NEGOCIO:
        - Solo se modifican los campos proporcionados.
        - Debe proporcionarse al menos un campo a modificar.
        - El correo electrónico debe ser único.
        - No se permite modificar el identificador.
        - No se permite modificar la contraseña.
        - No se permite modificar el rol del empleado.
        - El rol se establece durante el registro.
        - Los ascensos y cambios de rol quedan fuera
          del alcance actual del proyecto.

    EXCEPCIONES:
        ValidationError: datos de entrada no válidos.
        NotFoundError: empleado registrado no encontrado.
        ConflictError: correo electrónico duplicado.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: PATCH /empleados/{empleado_id}.
        Código HTTP recomendado en caso de éxito: 200.

        La API realiza una única llamada a esta función,
        independientemente de las tablas afectadas.

    TRANSACCIONES:
        Las modificaciones de empleados y usuarios se realizan
        dentro de una misma transacción.

        Si alguna operación falla, se revierten todos
        los cambios mediante rollback().

    SEGURIDAD:
        No se consulta ni se devuelve el password_hash.

        El control de identidad y permisos deberá realizarse
        antes de autorizar esta operación.

        La función no permite modificar los privilegios
        del usuario.
    """

    # 1. Validar el identificador del empleado.

    if type(empleado_id) is not int or empleado_id <= 0:
        raise ValidationError("Identificador de empleado no válido.")

    # 2. Comprobar que se ha proporcionado algún campo.

    if all(valor is None for valor in (nombre, apellido, telefono, email)):
        raise ValidationError("Debe proporcionar algún campo para actualizar.")

    # 3. Preparar los campos de la tabla empleados.

    campos_empleado = []
    valores_empleado = []

    # 4. Validar el nombre y el apellido.

    for campo, valor in (("nombre", nombre), ("apellido", apellido)):
        if valor is not None:
            if not isinstance(valor, str) or not valor.strip() or len(valor.strip()) > 100:
                raise ValidationError(f"El campo {campo} debe contener entre 1 y 100 caracteres.")

            campos_empleado.append(f"{campo} = %s")
            valores_empleado.append(valor.strip())

    # 5. Validar el teléfono opcional.
    #
    # None conserva el teléfono existente.
    # Una cadena vacía permite almacenar NULL.

    if telefono is not None:
        if not isinstance(telefono, str):
            raise ValidationError("El teléfono debe ser un texto.")

        telefono = telefono.strip()

        if len(telefono) > 20:
            raise ValidationError("El teléfono no puede superar 20 caracteres.")

        campos_empleado.append("telefono = %s")
        valores_empleado.append(telefono or None)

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

        # 9. Consultar y bloquear el empleado y su usuario.
        #
        # Se comprueba que el empleado dispone de una
        # cuenta asociada con un rol permitido.

        cursor.execute(
            """
            SELECT
                e.empleado_id,
                u.usuario_id
            FROM empleados e
            JOIN usuarios u
                ON e.empleado_id = u.empleado_id
            JOIN roles r
                ON u.rol_id = r.rol_id
            WHERE e.empleado_id = %s
                AND r.tipo_roles IN ('empleado', 'admin')
            FOR UPDATE OF e, u
            """,
            (empleado_id,),
        )

        empleado = cursor.fetchone()

        if empleado is None:
            raise NotFoundError("Empleado no encontrado.")

        usuario_id = empleado["usuario_id"]

        # 10. Actualizar los campos de la tabla empleados.
        #
        # Los nombres de los campos proceden de una lista
        # controlada por el Backend.
        #
        # Los valores se transmiten mediante parámetros.

        if campos_empleado:
            sql_empleado = (
                "UPDATE empleados SET " + ", ".join(campos_empleado) + " WHERE empleado_id = %s"
            )

            valores_empleado.append(empleado_id)

            cursor.execute(sql_empleado, tuple(valores_empleado))

        # 11. Actualizar el correo electrónico.
        #
        # La restricción UNIQUE de usuarios.email protege
        # frente a duplicidades en todo el sistema.
        #
        # No se modifica el rol_id ni el password_hash.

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
        # Se mantiene la misma estructura de retorno
        # que en ver_empleado().

        cursor.execute(
            """
            SELECT
                e.empleado_id,
                e.nombre,
                e.apellido,
                e.telefono,
                u.email,
                r.tipo_roles AS rol
            FROM empleados e
            JOIN usuarios u
                ON e.empleado_id = u.empleado_id
            JOIN roles r
                ON u.rol_id = r.rol_id
            WHERE e.empleado_id = %s
            """,
            (empleado_id,),
        )

        empleado_actualizado = cursor.fetchone()

        # 13. Confirmar todos los cambios.

        conexion.commit()

        # 14. Devolver los datos actualizados.

        return empleado_actualizado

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

        raise DatabaseError("No se ha podido actualizar el empleado.") from e

    finally:
        # 17. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")


# ------------------------------------------------------------
# 04.05 — ELIMINACIÓN CONDICIONADA DE UN EMPLEADO
# ------------------------------------------------------------


def eliminar_empleado(empleado_id):
    """
    Elimina físicamente un empleado y su cuenta de usuario
    siempre que se cumplan las reglas de negocio.

    PARÁMETROS:
        empleado_id (int): identificador único del empleado.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos del empleado eliminado.
            - empleado_id
            - nombre
            - apellido
            - telefono
            - email
            - rol

    REGLAS DE NEGOCIO:
        - Solo se permite eliminar empleados sin pedidos.
        - No se eliminan pedidos ni pagos históricos.
        - Se elimina también la cuenta de usuario asociada.
        - No se permite eliminar el último administrador.
        - El correo electrónico queda disponible para
          un futuro registro.
        - No se contempla la desactivación de cuentas
          ni la gestión de bajas laborales.

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: empleado registrado no encontrado.
        ConflictError: empleado con pedidos asociados
            o intento de eliminar el último administrador.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: DELETE /empleados/{empleado_id}.
        Código HTTP recomendado en caso de éxito: 200.
        Acceso reservado a administradores.

    TRANSACCIONES:
        La eliminación del usuario y del empleado se realiza
        dentro de una misma transacción.

        Si alguna operación falla, se revierten todos
        los cambios mediante rollback().

    SEGURIDAD:
        No se consulta ni se devuelve el password_hash.

        La autorización del administrador deberá comprobarse
        antes de ejecutar esta operación desde la API.

        Se protege la existencia de al menos un administrador
        para garantizar la gestión del sistema.
    """

    # 1. Validar el identificador del empleado.

    if type(empleado_id) is not int or empleado_id <= 0:
        raise ValidationError("Identificador de empleado no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()
        conexion.start_transaction()
        cursor = conexion.cursor(dictionary=True)

        # 4. Bloquear el registro del rol admin.
        #
        # Este bloqueo permite serializar las operaciones
        # de eliminación de empleados y evita que dos
        # eliminaciones concurrentes de administradores
        # dejen el sistema sin ningún administrador.

        cursor.execute(
            """
            SELECT rol_id
            FROM roles
            WHERE tipo_roles = %s
            FOR UPDATE
            """,
            ("admin",),
        )

        rol_admin = cursor.fetchone()

        if rol_admin is None:
            raise DatabaseError("El rol admin no está configurado.")

        # 5. Consultar y bloquear el empleado y su usuario.

        cursor.execute(
            """
            SELECT
                e.empleado_id,
                e.nombre,
                e.apellido,
                e.telefono,
                u.usuario_id,
                u.email,
                r.tipo_roles AS rol
            FROM empleados e
            JOIN usuarios u
                ON e.empleado_id = u.empleado_id
            JOIN roles r
                ON u.rol_id = r.rol_id
            WHERE e.empleado_id = %s
                AND r.tipo_roles IN ('empleado', 'admin')
            FOR UPDATE OF e, u
            """,
            (empleado_id,),
        )

        empleado = cursor.fetchone()

        if empleado is None:
            raise NotFoundError("Empleado no encontrado.")

        usuario_id = empleado["usuario_id"]

        # 6. Comprobar si existen pedidos asociados.
        #
        # Basta con encontrar un único pedido para impedir
        # la eliminación del empleado.

        cursor.execute(
            """
            SELECT pedido_id
            FROM pedidos
            WHERE empleado_id = %s
            LIMIT 1
            FOR UPDATE
            """,
            (empleado_id,),
        )

        if cursor.fetchone() is not None:
            raise ConflictError("No se puede eliminar un empleado con pedidos asociados.")

        # 7. Proteger al último administrador.
        #
        # Esta comprobación solo es necesaria cuando
        # el empleado que se desea eliminar es admin.
        #
        # Se busca otro administrador distinto del usuario
        # que se pretende eliminar.

        if empleado["rol"] == "admin":
            cursor.execute(
                """
                SELECT usuario_id
                FROM usuarios
                WHERE rol_id = %s
                    AND usuario_id <> %s
                    AND empleado_id IS NOT NULL
                LIMIT 1
                FOR UPDATE
                """,
                (rol_admin["rol_id"], usuario_id),
            )

            if cursor.fetchone() is None:
                raise ConflictError("No se puede eliminar el último administrador del sistema.")

        # 8. Eliminar primero la cuenta de usuario.
        #
        # usuarios.empleado_id es una clave foránea
        # que referencia a empleados.empleado_id.

        cursor.execute(
            """
            DELETE FROM usuarios
            WHERE usuario_id = %s
            """,
            (usuario_id,),
        )

        # 9. Eliminar el registro del empleado.

        cursor.execute(
            """
            DELETE FROM empleados
            WHERE empleado_id = %s
            """,
            (empleado_id,),
        )

        # 10. Preparar los datos que se devolverán.
        #
        # Se excluye usuario_id para mantener la estructura
        # de retorno del módulo de empleados.

        empleado_eliminado = {
            "empleado_id": empleado["empleado_id"],
            "nombre": empleado["nombre"],
            "apellido": empleado["apellido"],
            "telefono": empleado["telefono"],
            "email": empleado["email"],
            "rol": empleado["rol"],
        }

        # 11. Confirmar ambas eliminaciones.

        conexion.commit()

        # 12. Devolver los datos del empleado eliminado.

        return empleado_eliminado

    except (NotFoundError, ConflictError, DatabaseError):
        # 13. Revertir los cambios ante errores controlados.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 14. Revertir los cambios ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        # El error 1451 indica que existe una referencia
        # mediante una clave foránea que impide eliminar
        # el registro.

        if e.errno == 1451:
            raise ConflictError(
                "No se puede eliminar el empleado porque tiene registros asociados."
            ) from e

        raise DatabaseError("No se ha podido eliminar el empleado.") from e

    finally:
        # 15. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")
