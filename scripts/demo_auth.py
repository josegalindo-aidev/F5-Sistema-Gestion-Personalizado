# ============================================================
# demo_auth.py — Aplicación independiente de pruebas
# ============================================================
#
# OBJETIVO:
# Probar la API de autenticación mediante Swagger
# antes de integrarla en la aplicación principal.
#
# Este archivo no modifica main.py ni los endpoints
# de negocio desarrollados por otros miembros del equipo.
#
# ============================================================


from fastapi import FastAPI

from restaurante.api.routes.authentication import (
    router as authentication_router
)

from typing import Annotated

from fastapi import Depends

from restaurante.api.dependencies import require_roles


# 1. Crear la aplicación de pruebas.

app = FastAPI(
    title="Restaurante - API de Autenticación",
    description="Pruebas independientes de autenticación y seguridad.",
    version="0.1.0"
)


# 2. Registrar el router de autenticación.

app.include_router(authentication_router)

# ============================================================
# PRUEBAS DE AUTORIZACIÓN POR ROLES (RBAC)
# ============================================================
#
# Endpoints exclusivos de la aplicación de pruebas.
# No forman parte de la API de negocio.
#
# ============================================================


@app.get("/demo/cliente", tags=["Pruebas RBAC"])
def prueba_cliente(
    usuario: Annotated[
        dict,
        Depends(require_roles("cliente"))
    ]
):
    return {
        "mensaje": "Acceso permitido al cliente.",
        "rol": usuario["rol"]
    }


@app.get("/demo/personal", tags=["Pruebas RBAC"])
def prueba_personal(
    usuario: Annotated[
        dict,
        Depends(require_roles("empleado", "admin"))
    ]
):
    return {
        "mensaje": "Acceso permitido al personal.",
        "rol": usuario["rol"]
    }


@app.get("/demo/admin", tags=["Pruebas RBAC"])
def prueba_admin(
    usuario: Annotated[
        dict,
        Depends(require_roles("admin"))
    ]
):
    return {
        "mensaje": "Acceso permitido al administrador.",
        "rol": usuario["rol"]
    }