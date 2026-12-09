# ============================================================
# authentication.py — Autenticación y seguridad
# ============================================================
#
# OBJETIVO:
# Centralizar las operaciones relacionadas con la seguridad
# y la autenticación de los usuarios del restaurante.
#
# CONTEXTO DEL PROYECTO:
# El sistema dispone de dos interfaces principales:
#   - Interfaz del cliente.
#   - Interfaz del empleado.
#
# Todos los usuarios deben disponer de una cuenta registrada
# y de un rol asociado: cliente, empleado o admin.
#
# ESTRUCTURA DEL MÓDULO:
#
# MÓDULO 01 — GESTIÓN SEGURA DE CONTRASEÑAS
#   01.01 — hash_password()
#   01.02 — verify_password()
#
# MÓDULO 02 — AUTENTICACIÓN DE USUARIOS
#   02.01 — autenticar_usuario()
#
# MÓDULO 03 — GESTIÓN DE TOKENS JWT
#   03.01 — generar_token_acceso()
#   03.02 — validar_token_acceso()
#
# SEGURIDAD:
# - Nunca almacenar contraseñas en texto plano.
# - Nunca devolver password_hash al Frontend.
# - No registrar contraseñas ni tokens en archivos de log.
# - Utilizar Argon2id para proteger las contraseñas.
# - Utilizar JWT con autenticación simétrica mediante HS256
#   (HMAC-SHA256).
# - Verificar la firma y la expiración de los tokens.
# - Mantener la clave secreta fuera del código fuente.
# - No implementar algoritmos criptográficos propios.
#
# INTEGRACIÓN CON REPOSITORIES:
# clientes.py y empleados.py utilizan hash_password()
# durante el registro de nuevos usuarios.
#
# INTEGRACIÓN CON API:
# La API utiliza autenticar_usuario() para verificar
# las credenciales del usuario.
#
# Posteriormente, utiliza generar_token_acceso() para
# emitir un token de acceso y validar_token_acceso()
# para verificar los tokens recibidos.
#
# SEPARACIÓN DE RESPONSABILIDADES:
#
# BACKEND:
# - Gestión segura de contraseñas.
# - Verificación de credenciales e identidad.
# - Generación y validación de tokens JWT.
#
# API:
# - Gestión de endpoints y respuestas HTTP.
# - Extracción de tokens Bearer.
# - Comprobación de la identidad actual del usuario.
# - Autorización por roles y permisos.
# - Protección de endpoints y recursos.
#
# FRONTEND:
# - Inicio y cierre de sesión.
# - Gestión del token de acceso.
# - Presentación de las interfaces correspondientes.
#
# DEPENDENCIAS:
# - argon2-cffi: hashing y verificación de contraseñas.
# - PyJWT: generación y validación de tokens JWT.
# - mysql-connector-python: consulta de usuarios.
# - core.config: configuración de seguridad.
# - core.exceptions: excepciones del proyecto.
# - database.connection: conexión con MySQL.
#
# ============================================================



import mysql.connector

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from argon2.exceptions import VerificationError, InvalidHashError

from restaurante.database.connection import get_connection

from restaurante.core.exceptions import (
    ValidationError,
    RestauranteError,
    AuthenticationError,
    DatabaseError,
)


from datetime import datetime, timedelta, timezone

import jwt

from restaurante.core.config import settings




# ============================================================
# MÓDULO 01 — GESTIÓN SEGURA DE CONTRASEÑAS
# ============================================================

# Instancia reutilizable para generar y verificar hashes.
# PasswordHasher utiliza Argon2id por defecto y genera
# automáticamente un salt aleatorio para cada contraseña.

password_hasher = PasswordHasher()


# ------------------------------------------------------------
# 01.01 — GENERACIÓN DEL HASH DE UNA CONTRASEÑA
# ------------------------------------------------------------


def hash_password(password):
    """
    Genera un hash seguro a partir de una contraseña.

    PARÁMETROS:
        password (str): contraseña original del usuario.

    RETORNO:
        str: hash generado mediante Argon2id.

    REGLAS DE SEGURIDAD:
        - La contraseña debe ser una cadena de texto.
        - No se permite una contraseña vacía.
        - No se modifica la contraseña original.
        - El salt se genera automáticamente.
        - El hash resultante se almacena en password_hash.

    EXCEPCIONES:
        ValidationError: contraseña no válida.

    MODO DE USO:
        password_hash = hash_password(password)

    Esta función no almacena datos en MySQL.
    El almacenamiento corresponde a la función de registro.
    """

    # 1. Validar la contraseña recibida.

    if not isinstance(password, str) or not password.strip():
        raise ValidationError("Contraseña no válida.")

    # 2. Generar y devolver el hash seguro.

    return password_hasher.hash(password)


# ------------------------------------------------------------
# 01.02 — VERIFICACIÓN DE UNA CONTRASEÑA
# ------------------------------------------------------------


def verify_password(password, password_hash):
    """
    Comprueba si una contraseña corresponde al hash almacenado.

    PARÁMETROS:
        password (str): contraseña introducida por el usuario.
        password_hash (str): hash almacenado en la base de datos.

    RETORNO:
        bool:
            True: contraseña correcta.
            False: contraseña incorrecta.

    EXCEPCIONES:
        ValidationError: contraseña recibida no válida.
        RestauranteError: error interno de verificación.

    REGLAS DE SEGURIDAD:
        - El hash nunca se descifra.
        - La verificación se realiza mediante Argon2id.
        - No se exponen detalles técnicos del hash al usuario.

    MODO DE USO:
        resultado = verify_password(password, password_hash)

    Esta función no consulta directamente la base de datos.
    """

    # 1. Validar la contraseña recibida.

    if not isinstance(password, str) or not password.strip():
        raise ValidationError("Contraseña no válida.")

    try:
        # 2. Verificar la contraseña mediante Argon2.

        return password_hasher.verify(password_hash, password)

    except VerifyMismatchError:
        # 3. La contraseña no corresponde al hash almacenado.

        return False

    except (VerificationError, InvalidHashError) as e:
        # 4. Error interno durante la verificación del hash.

        raise RestauranteError(
            "No se ha podido verificar la contraseña."
        ) from e


# ============================================================
# MÓDULO 02 — AUTENTICACIÓN DE USUARIOS
# ============================================================
#
# OBJETIVO:
# Verificar la identidad de los usuarios registrados
# mediante correo electrónico y contraseña.
#
# REGLAS GENERALES:
# - Todos los usuarios disponen de una cuenta registrada.
# - El rol se obtiene directamente de la base de datos.
# - No se aceptan roles proporcionados por el Frontend.
# - No se devuelve password_hash.
# - No se distingue entre usuario inexistente
#   y contraseña incorrecta en los mensajes de error.
# - No se modifican los datos durante la autenticación.
# - La generación de tokens JWT corresponde al Módulo 03.
#
# ============================================================


# Hash auxiliar para realizar una verificación de contraseña
# incluso cuando el usuario no existe.
#
# Su objetivo es reducir las diferencias de tiempo entre
# un correo inexistente y una contraseña incorrecta.

_dummy_password_hash = password_hasher.hash(
    "Restaurante-Dummy-Password-No-Login"
)


# ------------------------------------------------------------
# 02.01 — AUTENTICACIÓN DE UN USUARIO
# ------------------------------------------------------------

def autenticar_usuario(email, password):
    """
    Verifica la identidad de un usuario registrado
    mediante su correo electrónico y contraseña.

    PARÁMETROS:
        email (str): correo electrónico del usuario.

        password (str): contraseña original introducida
            durante el inicio de sesión.

    RETORNO:
        dict: identidad del usuario autenticado.
            - usuario_id
            - email
            - rol
            - cliente_id
            - empleado_id

    REGLAS DE NEGOCIO:
        - El usuario debe estar registrado.
        - La contraseña debe corresponder al hash almacenado.
        - Cada usuario debe tener un único rol.
        - El rol cliente debe estar asociado a cliente_id.
        - Los roles empleado y admin deben estar asociados
          a empleado_id.
        - No se modifican los datos del usuario.

    EXCEPCIONES:
        ValidationError: parámetros no válidos.

        AuthenticationError: credenciales incorrectas.

        RestauranteError: inconsistencia interna o error
            durante la verificación de la contraseña.

        DatabaseError: error interno de MySQL.

    SEGURIDAD:
        - No se devuelve password_hash.
        - No se registra la contraseña.
        - No se modifica la contraseña introducida.
        - No se revela si el correo está registrado.
        - El rol se obtiene directamente de MySQL.
        - Se realiza una verificación auxiliar cuando
          el usuario no existe.

    INTEGRACIÓN CON API:
        Endpoint recomendado: POST /auth/login.
        Código HTTP recomendado en caso de éxito: 200.

        La API utilizará generar_token_acceso() para emitir
        el token JWT después de una autenticación correcta.

        La autorización posterior corresponde a la API.
    """

    # 1. Validar el correo electrónico.

    if not isinstance(email, str) or not email.strip():
        raise ValidationError(
            "Correo electrónico no válido."
        )

    email = email.strip().lower()

    if len(email) > 254:
        raise ValidationError(
            "Correo electrónico no válido."
        )

    # 2. Validar la contraseña.
    #
    # No se modifica la contraseña original.
    # No se aplica strip() al valor almacenado.

    if (
        not isinstance(password, str)
        or not password.strip()
        or len(password) > 128
    ):
        raise ValidationError(
            "Contraseña no válida."
        )

    # 3. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:

        # 4. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 5. Consultar el usuario y su rol asociado.

        sql = """
            SELECT
                u.usuario_id,
                u.email,
                u.password_hash,
                r.tipo_roles AS rol,
                u.cliente_id,
                u.empleado_id
            FROM usuarios u
            JOIN roles r
                ON u.rol_id = r.rol_id
            WHERE u.email = %s
        """

        cursor.execute(sql, (email,))

        # 6. Recuperar el usuario.

        usuario = cursor.fetchone()

    except mysql.connector.Error as e:

        # 7. Gestionar errores internos de MySQL.

        raise DatabaseError(
            "No se ha podido autenticar al usuario."
        ) from e

    finally:

        # 8. Liberar los recursos de conexión.
        #
        # La conexión no es necesaria durante
        # la verificación criptográfica.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()

    # 9. Comprobar si existe el usuario.
    #
    # Se utiliza un hash auxiliar para reducir
    # las diferencias de tiempo de respuesta.

    if usuario is None:

        verify_password(
            password,
            _dummy_password_hash
        )

        raise AuthenticationError(
            "Email o contraseña incorrectos."
        )

    # 10. Verificar la contraseña recibida.

    password_correcta = verify_password(
        password,
        usuario["password_hash"]
    )

    if not password_correcta:
        raise AuthenticationError(
            "Email o contraseña incorrectos."
        )

    # 11. Comprobar la coherencia entre el rol
    # y el perfil asociado al usuario.

    rol = usuario["rol"]

    if rol == "cliente":

        perfil_valido = (
            usuario["cliente_id"] is not None
            and usuario["empleado_id"] is None
        )

    elif rol in ("empleado", "admin"):

        perfil_valido = (
            usuario["empleado_id"] is not None
            and usuario["cliente_id"] is None
        )

    else:

        perfil_valido = False

    if not perfil_valido:
        raise RestauranteError(
            "No se ha podido autenticar al usuario."
        )

    # 12. Devolver únicamente los datos necesarios
    # para identificar al usuario autenticado.
    #
    # Nunca se devuelve password_hash.

    return {
        "usuario_id": usuario["usuario_id"],
        "email": usuario["email"],
        "rol": usuario["rol"],
        "cliente_id": usuario["cliente_id"],
        "empleado_id": usuario["empleado_id"]
    }



# ============================================================
# MÓDULO 03 — GESTIÓN DE TOKENS JWT
# ============================================================
#
# OBJETIVO:
# Generar y validar tokens de acceso para los usuarios
# previamente autenticados.
#
# REGLAS GENERALES:
# - Se utiliza JWT como mecanismo de identificación.
# - Los tokens se firman mediante HS256.
# - La clave secreta se obtiene de la configuración.
# - Todos los tokens tienen una fecha de expiración.
# - No se incluyen contraseñas ni datos personales
#   innecesarios en el payload.
# - No se realizan consultas SQL en este módulo.
# - No se depende de FastAPI.
#
# SEGURIDAD:
# - Nunca se utiliza una clave secreta por defecto.
# - La firma garantiza la integridad del token.
# - El contenido del payload no está cifrado.
# - Solo se generan tokens para identidades previamente
#   autenticadas por el sistema.
#
# ============================================================


# ------------------------------------------------------------
# 03.01 — GENERACIÓN DEL TOKEN DE ACCESO
# ------------------------------------------------------------


def generar_token_acceso(identidad):
    """
    Genera un token JWT para un usuario autenticado.

    PARÁMETROS:
        identidad (dict): identidad obtenida mediante
            autenticar_usuario().

    RETORNO:
        str: token JWT firmado.

    CLAIMS:
        sub: identificador único del usuario.
        rol: rol asociado al usuario.
        iat: fecha de emisión del token.
        exp: fecha de expiración del token.

    REGLAS DE SEGURIDAD:
        - El identificador se almacena como texto.
        - El rol debe proceder de una identidad autenticada.
        - No se incluyen contraseñas ni hashes.
        - Se utiliza una fecha UTC.
        - La configuración se obtiene desde settings.

    EXCEPCIONES:
        ValidationError: identidad no válida.
        RestauranteError: configuración JWT incorrecta
            o error interno durante la generación del token.

    INTEGRACIÓN CON API:
        La API llamará a esta función después de verificar
        correctamente las credenciales del usuario.

    MODO DE USO:
        identidad = autenticar_usuario(email, password)
        token = generar_token_acceso(identidad)
    """

    # 1. Validar la identidad recibida.

    if not isinstance(identidad, dict):
        raise ValidationError(
            "Identidad de usuario no válida."
        )

    usuario_id = identidad.get("usuario_id")
    rol = identidad.get("rol")

    if type(usuario_id) is not int or usuario_id <= 0:
        raise ValidationError(
            "Identificador de usuario no válido."
        )

    if rol not in ("cliente", "empleado", "admin"):
        raise ValidationError(
            "Rol de usuario no válido."
        )

    # 2. Comprobar la configuración de seguridad.

    if (
        not isinstance(settings.JWT_SECRET_KEY, str)
        or len(settings.JWT_SECRET_KEY.encode("utf-8")) < 32
        or not settings.JWT_SECRET_KEY.strip()
    ):
        raise RestauranteError(
            "La clave secreta JWT no está configurada "
            "correctamente."
        )

    if settings.JWT_ALGORITHM != "HS256":
        raise RestauranteError(
            "Algoritmo JWT no permitido."
        )

    minutos = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES

    if type(minutos) is not int or minutos <= 0:
        raise RestauranteError(
            "Tiempo de expiración JWT no válido."
        )

    # 3. Obtener la fecha de emisión del token.

    ahora = datetime.now(timezone.utc)

    # 4. Calcular la fecha de expiración.

    expiracion = ahora + timedelta(minutes=minutos)

    # 5. Construir el contenido del token.

    payload = {
        "sub": str(usuario_id),
        "rol": rol,
        "iat": ahora,
        "exp": expiracion
    }

    # 6. Firmar y devolver el token JWT.

    try:
        return jwt.encode(
            payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )

    except jwt.PyJWTError as e:
        raise RestauranteError(
            "No se ha podido generar el token de acceso."
        ) from e



# ------------------------------------------------------------
# 03.02 — VALIDACIÓN Y DECODIFICACIÓN DEL TOKEN DE ACCESO
# ------------------------------------------------------------


def validar_token_acceso(token):
    """
    Valida y decodifica un token JWT de acceso.

    PARÁMETROS:
        token (str): token JWT recibido.

    RETORNO:
        dict: payload del token validado.
            - sub
            - rol
            - iat
            - exp

    REGLAS DE SEGURIDAD:
        - Se verifica obligatoriamente la firma.
        - Solo se permite el algoritmo HS256.
        - Se comprueba la fecha de expiración.
        - Se comprueba la fecha de emisión.
        - Los claims obligatorios deben estar presentes.
        - El identificador y el rol deben ser válidos.
        - No se aceptan tokens manipulados.
        - No se realizan consultas SQL.
        - No se exponen detalles criptográficos al usuario.

    EXCEPCIONES:
        AuthenticationError: token ausente, inválido,
            manipulado o expirado.

        RestauranteError: configuración JWT incorrecta.

    INTEGRACIÓN CON API:
        La API extraerá el token de la cabecera Authorization
        y llamará a esta función.

        La existencia actual del usuario y sus permisos
        deberán comprobarse posteriormente desde la API.

    MODO DE USO:
        payload = validar_token_acceso(token)
        usuario_id = int(payload["sub"])
    """

    # 1. Validar el token recibido.

    if not isinstance(token, str) or not token.strip():
        raise AuthenticationError(
            "Token de acceso no válido."
        )

    # 2. Comprobar la configuración de seguridad.

    if (
        not isinstance(settings.JWT_SECRET_KEY, str)
        or len(settings.JWT_SECRET_KEY.encode("utf-8")) < 32
        or not settings.JWT_SECRET_KEY.strip()
    ):
        raise RestauranteError(
            "La clave secreta JWT no está configurada "
            "correctamente."
        )

    if settings.JWT_ALGORITHM != "HS256":
        raise RestauranteError(
            "Algoritmo JWT no permitido."
        )

    # 3. Verificar la firma y decodificar el token.

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=["HS256"],
            options={
                "require": ["sub", "rol", "iat", "exp"]
            }
        )

    except jwt.ExpiredSignatureError as e:

        raise AuthenticationError(
            "El token de acceso ha expirado."
        ) from e

    except jwt.InvalidTokenError as e:

        raise AuthenticationError(
            "Token de acceso no válido."
        ) from e

    # 4. Validar el identificador del usuario.

    sub = payload["sub"]

    if (
        not isinstance(sub, str)
        or not sub.isascii()
        or not sub.isdecimal()
        or len(sub) > 20
        or int(sub) <= 0
    ):
        raise AuthenticationError(
            "Token de acceso no válido."
        )

    # 5. Validar el rol incluido en el token.

    if payload["rol"] not in ("cliente", "empleado", "admin"):
        raise AuthenticationError(
            "Token de acceso no válido."
        )

    # 6. Comprobar la coherencia temporal del token.

    if (
        type(payload["iat"]) is not int
        or type(payload["exp"]) is not int
        or payload["exp"] <= payload["iat"]
    ):
        raise AuthenticationError(
            "Token de acceso no válido."
        )

    # 7. Devolver únicamente los claims necesarios.

    return {
        "sub": sub,
        "rol": payload["rol"],
        "iat": payload["iat"],
        "exp": payload["exp"]
    }


