# ============================================================
# authentication.py — Schemas de autenticación
# ============================================================
#
# OBJETIVO:
# Definir los contratos de datos utilizados por la API
# de autenticación mediante modelos de Pydantic.
#
# ESTRUCTURA DEL MÓDULO:
# 01 — TokenResponse
# 02 — UsuarioResponse
#
# REGLAS GENERALES:
# - No implementar lógica de negocio.
# - No realizar consultas SQL.
# - No generar ni validar tokens JWT.
# - No devolver contraseñas ni password_hash.
# - Mantener la compatibilidad con el Backend.
#
# NOTA:
# Los datos de entrada del login se reciben mediante
# OAuth2PasswordRequestForm de FastAPI.
# No es necesario definir un LoginRequest propio.
#
# ============================================================


from typing import Literal

from pydantic import BaseModel


# ============================================================
# 01 — RESPUESTA DEL TOKEN DE ACCESO
# ============================================================


class TokenResponse(BaseModel):
    """
    Define la respuesta devuelta después de una
    autenticación correcta.

    ENDPOINT:
        POST /auth/login

    CAMPOS:
        access_token: token JWT firmado por el Backend.
        token_type: tipo de token, siempre "bearer".
    """

    access_token: str
    token_type: Literal["bearer"] = "bearer"


# ============================================================
# 02 — RESPUESTA DE IDENTIDAD DEL USUARIO
# ============================================================


class UsuarioResponse(BaseModel):
    """
    Define los datos de identidad del usuario autenticado.

    ENDPOINT:
        GET /auth/me

    ORIGEN DE LOS DATOS:
        autenticar_usuario()
        ver_usuario()

    ROLES PERMITIDOS:
        cliente, empleado y admin.

    SEGURIDAD:
        No incluye la contraseña ni el password_hash.
    """

    usuario_id: int
    email: str
    rol: Literal["cliente", "empleado", "admin"]
    cliente_id: int | None
    empleado_id: int | None