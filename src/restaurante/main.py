# ============================================================
# MAIN - PUNTO DE ENTRADA DE LA APLICACIÓN
# ============================================================
#
# OBJETIVO:
#
# Crear y configurar la aplicación FastAPI del restaurante.
#
# Este archivo es el punto de entrada de la aplicación.
# Desde aquí se registran los diferentes routers de la API.
#
# Cada router contiene los endpoints correspondientes
# a una determinada entidad o funcionalidad del restaurante.
#
# RESPONSABILIDADES:
#
# 1. Crear la instancia principal de FastAPI.
# 2. Configurar la información general de la aplicación.
# 3. Registrar los routers de los diferentes módulos.
# 4. Proporcionar un endpoint de comprobación del servidor.
#
# IMPORTANTE:
#
# Este archivo no debe contener consultas SQL ni lógica
# de negocio. Su función principal es conectar los módulos
# de la aplicación.
#
# ============================================================


# ============================================================
# 1. IMPORTACIONES
# ============================================================

# FastAPI permite crear la aplicación principal.

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from restaurante.api.request_logging import registrar_peticiones

# Importamos el router que contiene los endpoints de platos.
#
# Utilizamos un alias para distinguirlo de los futuros
# routers de menús, clientes, pedidos, pagos, etc.
from restaurante.api.routes.authentication import router as authentication_router
from restaurante.api.routes.caja import router as caja_router
from restaurante.api.routes.clientes import router as clientes_router
from restaurante.api.routes.empleados import router as empleados_router
from restaurante.api.routes.exportaciones import router as exportaciones_router
from restaurante.api.routes.menus import router as menus_router
from restaurante.api.routes.pagos import router as pagos_router
from restaurante.api.routes.pedidos import router as pedidos_router
from restaurante.api.routes.platos import router as platos_router
from restaurante.api.routes.usuarios import router as usuarios_router
from restaurante.api.routes.websocket import router as websocket_router
from restaurante.core.logging_config import configurar_logging

# ============================================================
# 2. CREAR Y CONFIGURAR LA APLICACIÓN
# ============================================================


def create_app() -> FastAPI:
    """
    Crea, configura y devuelve la aplicación FastAPI
    del sistema de gestión del restaurante.
    """

    # --------------------------------------------------------
    # PASO 1. CREAR LA INSTANCIA DE FASTAPI
    # --------------------------------------------------------
    #
    # title:
    #     Nombre de la aplicación.
    #
    # description:
    #     Descripción general de la API.
    #
    # version:
    #     Versión actual de la API.
    #
    # Esta información aparecerá automáticamente
    # en la documentación de Swagger.

    configurar_logging()

    app = FastAPI(
        title="API - Restaurante Autoservicio",
        description="Sistema de gestión de un restaurante.",
        version="0.1.0",
    )
    registrar_peticiones(app)

    # --------------------------------------------------------
    # PASO 2. REGISTRAR LOS ROUTERS
    # --------------------------------------------------------
    #
    # include_router() incorpora los endpoints de un router
    # a la aplicación principal.
    #
    # Si un router no está registrado aquí, sus endpoints
    # no estarán disponibles al iniciar el servidor.

    app.include_router(authentication_router)
    app.include_router(platos_router)
    app.include_router(menus_router)
    app.include_router(clientes_router)
    app.include_router(usuarios_router)
    app.include_router(websocket_router)
    app.include_router(caja_router)
    app.include_router(empleados_router)
    app.include_router(exportaciones_router)
    app.include_router(pagos_router)
    app.include_router(pedidos_router)

    # --------------------------------------------------------
    # FRONTEND - STATIC FILES CONFIGURATION
    # --------------------------------------------------------
    #
    # OBJECTIVE:
    #
    # Serve the HTML, CSS and JavaScript files
    # located in the web directory.
    #
    # The Frontend and the API share the same server.
    #
    # Path(__file__).resolve().parent:
    #     Locates the directory containing main.py.
    #
    # StaticFiles:
    #     Allows the browser to access static resources.
    #
    # html=True:
    #     Automatically serves index.html when accessing
    #     the /web/ directory.
    #
    # --------------------------------------------------------

    web_directory = Path(__file__).resolve().parent / "web"

    app.mount("/web", StaticFiles(directory=web_directory, html=True), name="web")

    # --------------------------------------------------------
    # FUTUROS ROUTERS
    # --------------------------------------------------------
    #
    # A medida que se implementen nuevos módulos,
    # deberán importarse y registrarse en este archivo.
    #
    # Ejemplos:
    #
    #
    # La API de autenticación ya está integrada.
    # Los permisos se aplicarán a los endpoints de negocio
    # mediante las dependencias de seguridad.
    #
    # --------------------------------------------------------

    # --------------------------------------------------------
    # PASO 3. COMPROBAR EL ESTADO DEL SERVIDOR
    # --------------------------------------------------------
    #
    # ENDPOINT:
    # GET /
    #
    # Este endpoint permite comprobar que la aplicación
    # FastAPI está funcionando correctamente.
    #
    # No realiza ninguna consulta a MySQL.
    # Por tanto, no comprueba el estado de la base de datos.

    @app.get("/", tags=["Sistema"])
    def comprobar_servidor():
        return {"mensaje": "API del restaurante en funcionamiento", "estado": "OK"}

    # --------------------------------------------------------
    # PASO 4. DEVOLVER LA APLICACIÓN CONFIGURADA
    # --------------------------------------------------------

    return app


# ============================================================
# 3. INSTANCIA PRINCIPAL DE LA APLICACIÓN
# ============================================================
#
# Ejecutamos create_app() para obtener la aplicación
# que utilizará Uvicorn al iniciar el servidor.
#
# COMANDO DE ARRANQUE:
#
# python -m uvicorn restaurante.main:app --reload
#
# DOCUMENTACIÓN AUTOMÁTICA:
#
# Swagger: http://127.0.0.1:8000/docs
# ReDoc:   http://127.0.0.1:8000/redoc

# FRONTEND:
# http://127.0.0.1:8000/web/
#
# ============================================================

app = create_app()
