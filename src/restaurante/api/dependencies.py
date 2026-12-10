# Registrar aquí las dependencias del adaptador HTTP elegido.
# ============================================================
# dependencies.py — Dependencias de seguridad
# ============================================================
#
# OBJETIVO:
# Centralizar las dependencias de autenticación y
# autorización utilizadas por los endpoints de FastAPI.
#
# ESTRUCTURA DEL MÓDULO:
#
# MÓDULO 00 — CONFIGURACIÓN DE OAUTH2
# MÓDULO 01 — IDENTIDAD DEL USUARIO ACTUAL
# MÓDULO 02 — AUTORIZACIÓN POR ROLES
#
# REGLAS GENERALES:
# - No realizar consultas SQL directamente.
# - Reutilizar las funciones del Backend.
# - No implementar algoritmos criptográficos.
# - No confiar en la identidad enviada por el Frontend.
# - Proteger los endpoints mediante dependencias reutilizables.
#
# ============================================================


from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from restaurante.core.authentication import validar_token_acceso

from restaurante.repositories.usuarios import ver_usuario

from restaurante.core.exceptions import (
    AuthenticationError,
    NotFoundError,
    DatabaseError,
    RestauranteError
)


# ============================================================
# MÓDULO 00 — CONFIGURACIÓN DE OAUTH2
# ============================================================
#
# tokenUrl indica a Swagger dónde debe solicitar el
# token de acceso durante el proceso de autenticación.
#
# OAuth2PasswordBearer extrae el token de la cabecera:
#
# Authorization: Bearer <token>
#
# Esta dependencia no valida la firma ni la expiración.
# La validación criptográfica corresponde al Backend.
#
# ============================================================


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="auth/login"
)


# ============================================================
# MÓDULO 01 — IDENTIDAD DEL USUARIO ACTUAL
# ============================================================
#
# OBJETIVO:
# Obtener la identidad actual del usuario a partir
# del token JWT enviado en la petición HTTP.
#
# FUNCIONES DEL BACKEND UTILIZADAS:
# - validar_token_acceso()
# - ver_usuario()
#
# REGLAS DE SEGURIDAD:
# - No confiar únicamente en el contenido del JWT.
# - Comprobar que el usuario sigue existiendo.
# - Comprobar que el rol actual coincide con el token.
# - Verificar la coherencia del perfil asociado.
# - No realizar consultas SQL directamente.
# - No devolver contraseñas ni password_hash.
#
# ============================================================


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)]
) -> dict:
    """
    Obtiene la identidad actual del usuario autenticado.

    PARÁMETROS:
        token (str): token JWT extraído automáticamente
            de la cabecera Authorization.

    RETORNO:
        dict: identidad actual del usuario.
            - usuario_id
            - email
            - rol
            - cliente_id
            - empleado_id

    RESPUESTAS HTTP:
        401: identidad no válida o token expirado.
        500: error interno del sistema.
    """

    try:

        # 1. Validar y decodificar el token JWT.

        payload = validar_token_acceso(token)

        # 2. Recuperar el identificador del usuario.

        usuario_id = int(payload["sub"])

        # 3. Consultar la identidad actual en MySQL
        # mediante la función del Backend.

        usuario = ver_usuario(usuario_id)

        # 4. Comprobar que el rol actual coincide
        # con el rol incluido en el token.

        if usuario["rol"] != payload["rol"]:
            raise AuthenticationError(
                "La identidad del usuario ha cambiado. "
                "Debe iniciar sesión de nuevo."
            )

        # 5. Comprobar la coherencia del perfil.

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
                "Perfil de usuario inconsistente."
            )

        # 6. Devolver la identidad actual del usuario.

        return usuario

    # 7. Gestionar los errores de autenticación.

    except (AuthenticationError, NotFoundError) as e:

        raise HTTPException(
            status_code=401,
            detail="Credenciales de acceso no válidas.",
            headers={"WWW-Authenticate": "Bearer"}
        ) from e

    # 8. Gestionar los errores de base de datos.

    except DatabaseError as e:

        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos."
        ) from e

    # 9. Gestionar otros errores internos del sistema.

    except RestauranteError as e:

        raise HTTPException(
            status_code=500,
            detail="Error interno del sistema."
        ) from e

# ============================================================
# MÓDULO 02 — AUTORIZACIÓN POR ROLES (RBAC)
# ============================================================
#
# OBJETIVO:
# Restringir el acceso a los endpoints según el rol
# del usuario autenticado.
#
# RBAC:
# Role-Based Access Control.
#
# ROLES DISPONIBLES:
# - cliente
# - empleado
# - admin
#
# REGLAS DE SEGURIDAD:
# - Comprobar primero la identidad del usuario.
# - Utilizar el rol actual obtenido de MySQL.
# - No confiar en roles enviados por el Frontend.
# - Denegar el acceso cuando el rol no está autorizado.
# - No sustituir el control de propiedad de los recursos.
#
# ============================================================


def require_roles(*roles_permitidos: str):
    """
    Genera una dependencia reutilizable de autorización
    basada en los roles permitidos.

    PARÁMETROS:
        roles_permitidos: uno o varios roles autorizados.

    RETORNO:
        Función de comprobación de permisos.

    RESPUESTAS HTTP:
        401: usuario no autenticado.
        403: permisos insuficientes.
        500: error interno del sistema.

    EJEMPLOS DE USO:
        Depends(require_roles("admin"))

        Depends(require_roles("empleado", "admin"))
    """

    # 1. Comprobar la configuración de los roles.

    roles_validos = ("cliente", "empleado", "admin")

    if not roles_permitidos or any(
        rol not in roles_validos
        for rol in roles_permitidos
    ):
        raise ValueError(
            "Configuración de roles no válida."
        )

    # 2. Definir la dependencia de autorización.

    def comprobar_rol(
        usuario: Annotated[dict, Depends(get_current_user)]
    ) -> dict:

        # 3. Comprobar los permisos del usuario.

        if usuario["rol"] not in roles_permitidos:

            raise HTTPException(
                status_code=403,
                detail="Permisos insuficientes."
            )

        # 4. Devolver la identidad del usuario autorizado.

        return usuario

    # 5. Devolver la dependencia configurada.

    return comprobar_rol