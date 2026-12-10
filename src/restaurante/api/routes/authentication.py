# ============================================================
# authentication.py — API de autenticación
# ============================================================
#
# OBJETIVO:
# Exponer las operaciones de autenticación mediante
# endpoints HTTP utilizando FastAPI.
#
# ESTRUCTURA DEL MÓDULO:
#
# MÓDULO 00 — CONFIGURACIÓN DEL ROUTER
# MÓDULO 01 — INICIO DE SESIÓN
# MÓDULO 02 — CONSULTA DE LA IDENTIDAD ACTUAL
#
# REGLAS GENERALES:
# - Reutilizar las funciones del Backend.
# - Reutilizar las dependencias de seguridad.
# - No realizar consultas SQL directamente.
# - No implementar algoritmos criptográficos.
# - No devolver contraseñas ni password_hash.
# - Convertir las excepciones en respuestas HTTP.
#
# ============================================================


from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from restaurante.core.authentication import (
    autenticar_usuario,
    generar_token_acceso
)

from restaurante.core.exceptions import (
    ValidationError,
    AuthenticationError,
    DatabaseError,
    RestauranteError
)

from restaurante.api.schemas.authentication import (
    TokenResponse,
    UsuarioResponse
)

from restaurante.api.dependencies import get_current_user




# ============================================================
# MÓDULO 00 — CONFIGURACIÓN DEL ROUTER
# ============================================================


router = APIRouter(
    prefix="/auth",
    tags=["Autenticación"]
)


# ============================================================
# MÓDULO 01 — INICIO DE SESIÓN
# ============================================================
#
# ENDPOINT:
# POST /auth/login
#
# OBJETIVO:
# Autenticar al usuario mediante su correo electrónico
# y contraseña, y devolver un token JWT de acceso.
#
# FUNCIONES DEL BACKEND UTILIZADAS:
# - autenticar_usuario()
# - generar_token_acceso()
#
# REGLAS DE SEGURIDAD:
# - No requiere autenticación previa.
# - El rol se obtiene directamente del Backend.
# - No se aceptan roles enviados por el Frontend.
# - No se devuelve la contraseña ni el password_hash.
# - No se exponen detalles internos del sistema.
#
# FORMATO DE ENTRADA:
# application/x-www-form-urlencoded
#
# FORMATO DE SALIDA:
# application/json
#
# ============================================================


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=200
)
def login(
    form_data: Annotated[
        OAuth2PasswordRequestForm,
        Depends()
    ]
) -> TokenResponse:
    """
    Autentica al usuario y genera un token JWT de acceso.

    PARÁMETROS:
        username: correo electrónico del usuario.
        password: contraseña original del usuario.

    RETORNO:
        TokenResponse:
            - access_token
            - token_type

    RESPUESTAS HTTP:
        200: autenticación correcta.
        400: datos de entrada no válidos.
        401: credenciales incorrectas.
        422: petición no válida.
        500: error interno del sistema.
    """

    try:

        # 1. Verificar las credenciales del usuario.
        #
        # OAuth2 utiliza el campo username.
        # En nuestro sistema, username corresponde al email.

        identidad = autenticar_usuario(
            email=form_data.username,
            password=form_data.password
        )

        # 2. Generar el token JWT de acceso.

        token = generar_token_acceso(identidad)

        # 3. Construir y devolver la respuesta.

        return TokenResponse(
            access_token=token
        )

    # 4. Gestionar los datos de entrada no válidos.

    except ValidationError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        ) from e

    # 5. Gestionar las credenciales incorrectas.

    except AuthenticationError as e:

        raise HTTPException(
            status_code=401,
            detail="Email o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"}
        ) from e

    # 6. Gestionar los errores de base de datos.

    except DatabaseError as e:

        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos."
        ) from e

    # 7. Gestionar otros errores internos.

    except RestauranteError as e:

        raise HTTPException(
            status_code=500,
            detail="Error interno del sistema."
        ) from e

# ============================================================
# MÓDULO 02 — CONSULTA DE LA IDENTIDAD ACTUAL
# ============================================================
#
# ENDPOINT:
# GET /auth/me
#
# OBJETIVO:
# Obtener los datos de identidad del usuario autenticado.
#
# DEPENDENCIA UTILIZADA:
# - get_current_user()
#
# REGLAS DE SEGURIDAD:
# - Requiere un token JWT válido.
# - El usuario debe seguir existiendo en la base de datos.
# - La identidad se obtiene mediante la dependencia.
# - No se acepta un usuario_id enviado por el Frontend.
# - No se devuelve la contraseña ni el password_hash.
# - Se permite el acceso a todos los roles autenticados.
#
# ============================================================


@router.get(
    "/me",
    response_model=UsuarioResponse,
    status_code=200
)
def me(
    usuario: Annotated[
        dict,
        Depends(get_current_user)
    ]
) -> dict:
    """
    Devuelve la identidad actual del usuario autenticado.

    RETORNO:
        - usuario_id
        - email
        - rol
        - cliente_id
        - empleado_id

    RESPUESTAS HTTP:
        200: identidad obtenida correctamente.
        401: usuario no autenticado o token no válido.
        500: error interno del sistema.
    """

    # La dependencia get_current_user() ya verifica
    # el token y recupera la identidad del usuario.

    return usuario