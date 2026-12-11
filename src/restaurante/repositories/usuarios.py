import mysql.connector

from restaurante.core.exceptions import DatabaseError, NotFoundError, ValidationError
from restaurante.database.connection import get_connection

# ============================================================
# MÓDULO 05 — GESTIÓN DE USUARIOS Y ROLES
# ============================================================
#
# OBJETIVO:
# Consultar las cuentas de usuario y los roles del sistema.
#
# REGLAS GENERALES:
# - Cada usuario tiene un único rol.
# - Roles permitidos: cliente, empleado y admin.
# - Cada usuario pertenece a un cliente o a un empleado.
# - El registro y la eliminación de usuarios se gestionan
#   desde los módulos de clientes y empleados.
# - No se contempla el cambio de contraseña.
# - No se contempla el cambio de rol.
# - Nunca se consulta ni se devuelve el password_hash
#   en las operaciones de consulta general.
#
# ============================================================


# ------------------------------------------------------------
# 05.01 — CONSULTA GENERAL DE USUARIOS
# ------------------------------------------------------------


def ver_usuarios(email=None, rol=None, limit=10, offset=0):
    """
    Consulta las cuentas de usuario registradas en el sistema.

    PARÁMETROS:
        email (str): filtro opcional por correo electrónico.
        rol (str): filtro opcional por rol.
            Valores permitidos: cliente, empleado, admin.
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

        Cada usuario contiene:
            - usuario_id
            - email
            - rol
            - cliente_id
            - empleado_id

    REGLAS DE NEGOCIO:
        - Los filtros pueden combinarse.
        - La ausencia de resultados devuelve una lista vacía.
        - La consulta no modifica ningún dato.

    EXCEPCIONES:
        ValidationError: parámetros no válidos.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /usuarios.
        Código HTTP recomendado: 200.

    SEGURIDAD:
        No se consulta ni se devuelve el password_hash.
        Acceso reservado a administradores.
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

    # 3. Validar el filtro por correo electrónico.

    if email is not None:
        if not isinstance(email, str) or not email.strip() or len(email.strip()) > 254:
            raise ValidationError("Filtro de correo electrónico no válido.")

        condiciones.append("u.email LIKE %s")
        parametros.append(f"%{email.strip().lower()}%")

    # 4. Validar el filtro por rol.

    if rol is not None:
        if rol not in ("cliente", "empleado", "admin"):
            raise ValidationError("El rol debe ser cliente, empleado o admin.")

        condiciones.append("r.tipo_roles = %s")
        parametros.append(rol)

    # 5. Construir la relación entre usuarios y roles.

    relacion = """
        FROM usuarios u
        JOIN roles r
            ON u.rol_id = r.rol_id
    """

    where = " WHERE " + " AND ".join(condiciones) if condiciones else ""

    # 6. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 7. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 8. Obtener el total de registros filtrados.

        sql_total = "SELECT COUNT(*) AS total " + relacion + where

        cursor.execute(sql_total, tuple(parametros))

        total = cursor.fetchone()["total"]

        # 9. Consultar los usuarios.

        sql = """
            SELECT
                u.usuario_id,
                u.email,
                r.tipo_roles AS rol,
                u.cliente_id,
                u.empleado_id
        """

        sql += relacion + where

        sql += """
            ORDER BY u.usuario_id
            LIMIT %s OFFSET %s
        """

        cursor.execute(sql, tuple(parametros + [limit, offset]))

        usuarios = cursor.fetchall()

        # 10. Devolver los datos y la paginación.

        return {"total": total, "limit": limit, "offset": offset, "datos": usuarios}

    except mysql.connector.Error as e:
        # 11. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se han podido consultar los usuarios.") from e

    finally:
        # 12. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 05.02 — CONSULTA INDIVIDUAL DE UN USUARIO
# ------------------------------------------------------------


def ver_usuario(usuario_id):
    """
    Consulta una cuenta de usuario mediante su clave primaria.

    PARÁMETROS:
        usuario_id (int): identificador único del usuario.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos del usuario.
            - usuario_id
            - email
            - rol
            - cliente_id
            - empleado_id

    REGLAS DE NEGOCIO:
        - Cada usuario tiene un único rol.
        - Cada usuario pertenece a un cliente o empleado.
        - cliente_id o empleado_id puede ser None,
          respetando la restricción XOR.
        - La consulta no modifica ningún dato.
        - Se mantiene la misma estructura de datos que
          en ver_usuarios(), sin información de paginación.

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: usuario no encontrado.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /usuarios/{usuario_id}.
        Código HTTP recomendado en caso de éxito: 200.

    SEGURIDAD:
        No se consulta ni se devuelve el password_hash.

        El acceso deberá limitarse al propio usuario
        o a un administrador autorizado.

        El control de identidad y permisos se realizará
        posteriormente mediante el sistema de autenticación
        y autorización.
    """

    # 1. Validar el identificador recibido.

    if type(usuario_id) is not int or usuario_id <= 0:
        raise ValidationError("Identificador de usuario no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 4. Consultar el usuario y su rol asociado.

        sql = """
            SELECT
                u.usuario_id,
                u.email,
                r.tipo_roles AS rol,
                u.cliente_id,
                u.empleado_id
            FROM usuarios u
            JOIN roles r
                ON u.rol_id = r.rol_id
            WHERE u.usuario_id = %s
        """

        cursor.execute(sql, (usuario_id,))

        # 5. Recuperar un único registro.

        usuario = cursor.fetchone()

        # 6. Comprobar si existe el usuario.

        if usuario is None:
            raise NotFoundError("Usuario no encontrado.")

        # 7. Devolver los datos del usuario.

        return usuario

    except mysql.connector.Error as e:
        # 8. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se ha podido consultar el usuario.") from e

    finally:
        # 9. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 05.03 — CONSULTA DE ROLES DEL SISTEMA
# ------------------------------------------------------------


def ver_roles():
    """
    Consulta los roles configurados en el sistema.

    PARÁMETROS:
        No requiere parámetros.

    RETORNO:
        list[dict]: lista de roles disponibles.

        Cada rol contiene:
            - rol_id
            - rol

    REGLAS DE NEGOCIO:
        - Los roles forman parte de la configuración
          del sistema.
        - Los roles previstos son cliente, empleado y admin.
        - No se contempla la creación, modificación
          ni eliminación de roles desde la aplicación.
        - No se requiere paginación.
        - La consulta no modifica ningún dato.
        - Los identificadores se obtienen directamente
          de la base de datos.

    EXCEPCIONES:
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /roles.
        Código HTTP recomendado: 200.

    SEGURIDAD:
        Consulta de configuración del sistema.
        El acceso deberá limitarse al personal autorizado.
    """

    # 1. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 2. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 3. Consultar los roles configurados.

        sql = """
            SELECT
                rol_id,
                tipo_roles AS rol
            FROM roles
            ORDER BY rol_id
        """

        cursor.execute(sql)

        # 4. Recuperar todos los roles.

        roles = cursor.fetchall()

        # 5. Devolver los datos.

        return roles

    except mysql.connector.Error as e:
        # 6. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se han podido consultar los roles.") from e

    finally:
        # 7. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()
