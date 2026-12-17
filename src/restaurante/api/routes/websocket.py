# ============================================================
# WEBSOCKET - ENDPOINT DE COMUNICACI脫N EN TIEMPO REAL
# ============================================================
#
# RESPONSABILIDADES:
# 1. Recibir conexiones WebSocket.
# 2. Autenticar al usuario mediante JWT.
# 3. Registrar conexiones autenticadas.
# 4. Controlar la expiraci贸n del token.
# 5. Eliminar conexiones desconectadas.
#
# ============================================================

import asyncio
import time

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

from restaurante.api.dependencies import get_current_user
from restaurante.core.authentication import validar_token_acceso
from restaurante.core.exceptions import AuthenticationError
from restaurante.infrastructure.realtime.manager import manager

router = APIRouter()
# Or铆genes autorizados durante el desarrollo local.
ALLOWED_ORIGINS = {
    "http://127.0.0.1:8000",
    "http://localhost:8000",
}


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):

    # Validar el origen antes de aceptar la conexi贸n.
    origin = websocket.headers.get("origin")

    if origin not in ALLOWED_ORIGINS:
        await websocket.close(code=1008)
        return

    await websocket.accept()

    try:
        # ====================================================
        # 01. RECIBIR TOKEN DE AUTENTICACI脫N
        # ====================================================

        token = await asyncio.wait_for(
            websocket.receive_text(),
            timeout=10,
        )

        # ====================================================
        # 02. VALIDAR TOKEN E IDENTIDAD
        # ====================================================

        identidad = await run_in_threadpool(
            get_current_user,
            token,
        )

        payload = validar_token_acceso(token)
        expiracion = payload["exp"]

        # Comprobar que el token sigue vigente.
        if expiracion <= time.time():
            await websocket.close(code=1008)
            return

        # ====================================================
        # 03. REGISTRAR CONEXI脫N AUTENTICADA
        # ====================================================

        await manager.connect(websocket, identidad)

        await websocket.send_json(
            {
                "tipo": "conexion_exitosa",
                "usuario_id": identidad["usuario_id"],
                "rol": identidad["rol"],
            }
        )

        # ====================================================
        # 04. MANTENER CONEXI脫N HASTA LA EXPIRACI脫N
        # ====================================================

        while True:
            tiempo_restante = expiracion - time.time()

            if tiempo_restante <= 0:
                await websocket.close(code=1008)
                break

            await asyncio.wait_for(
                websocket.receive_text(),
                timeout=tiempo_restante,
            )

    # ========================================================
    # 05. CONTROL DE EXCEPCIONES
    # ========================================================

    except TimeoutError:
        manager.disconnect(websocket)
        await websocket.close(code=1008)

    except AuthenticationError:
        await websocket.close(code=1008)

    except HTTPException as error:
        codigo = 1008 if error.status_code < 500 else 1011
        await websocket.close(code=codigo)

    except WebSocketDisconnect:
        pass

    # ========================================================
    # 06. LIMPIEZA DE CONEXIONES
    # ========================================================

    finally:
        manager.disconnect(websocket)
