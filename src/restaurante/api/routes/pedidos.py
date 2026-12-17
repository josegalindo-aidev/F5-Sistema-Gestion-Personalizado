"""Endpoints para la gestión de pedidos del restaurante."""

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from restaurante.api.dependencies import require_roles
from restaurante.core.exceptions import (
    ConflictError,
    DatabaseError,
    NotFoundError,
    ValidationError,
)
from restaurante.infrastructure.realtime.events import (
    notificar_pedido_confirmado,
    notificar_pedido_finalizado,
    notificar_pedido_pagado,
)
from restaurante.repositories import (
    crear_pedido,
    eliminar_pedido,
    finalizar_pedido,
    reclamar_pedido,
    registrar_pago,
    ver_pagos,
    ver_pedido,
    ver_pedidos,
)

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])

logger = logging.getLogger(__name__)


# ============================================================
# NOTIFICACIONES EN TIEMPO REAL
# ============================================================


async def notificar_pago_seguro(pedido_id: int) -> None:
    """Notifica un pago sin comprometer el resultado de la operación."""
    try:
        await notificar_pedido_pagado(pedido_id)
    except Exception:
        logger.exception(
            "Error al notificar el pago del pedido %s",
            pedido_id,
        )


async def notificar_estado_seguro(
    pedido_id: int,
    resultado: dict,
    estado: str,
) -> None:
    """Notifica al cliente sin comprometer la operación de negocio."""
    try:
        cliente_id = resultado["cliente_id"]

        if estado == "confirmado":
            await notificar_pedido_confirmado(
                pedido_id,
                cliente_id,
            )
        elif estado == "finalizado":
            await notificar_pedido_finalizado(
                pedido_id,
                cliente_id,
            )

    except Exception:
        logger.exception(
            "Error al notificar el pedido %s",
            pedido_id,
        )


# ============================================================
# MODELOS DE DATOS
# ============================================================


class MenuPedido(BaseModel):
    model_config = ConfigDict(extra="forbid")
    menu_id: StrictInt
    cantidad: StrictInt


class PedidoCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")
    menus: list[MenuPedido] = Field(min_length=1)


class PagoCrear(BaseModel):
    model_config = ConfigDict(extra="forbid")
    metodo_pago: str


class EstadoPedido(BaseModel):
    model_config = ConfigDict(extra="forbid")
    estado: Literal["finalizado"]


# ============================================================
# CONTROL DE ACCESO
# ============================================================


def comprobar_acceso_pedido(usuario: dict, pedido: dict) -> None:
    """Restringe a los clientes el acceso a sus propios pedidos."""
    if usuario["rol"] == "cliente" and pedido["cliente_id"] != usuario["cliente_id"]:
        raise HTTPException(
            status_code=403,
            detail="No tienes acceso a este pedido.",
        )


# ============================================================
# CONSULTAR PEDIDOS
# ============================================================


@router.get(
    "",
    summary="Consultar pedidos",
    responses={
        400: {"description": "Parámetros de consulta no válidos"},
        401: {"description": "Autenticación requerida o no válida"},
        403: {"description": "Permisos insuficientes"},
        500: {"description": "Error interno de base de datos"},
    },
)
def listar_pedidos(
    usuario: Annotated[dict, Depends(require_roles("cliente", "empleado", "admin"))],
    estado: str | None = None,
    fecha: str | None = None,
    empleado_id: int | None = None,
    sin_asignar: bool = False,
    limit: int = 10,
    offset: int = 0,
):
    """Lista los pedidos propios de un cliente o los pedidos disponibles para el personal."""
    try:
        if usuario["rol"] == "cliente" and (empleado_id is not None or sin_asignar):
            raise HTTPException(
                status_code=403,
                detail="Filtro reservado al personal.",
            )

        cliente_id = usuario["cliente_id"] if usuario["rol"] == "cliente" else None

        return ver_pedidos(
            cliente_id=cliente_id,
            empleado_id=empleado_id,
            estado=estado,
            fecha=fecha,
            sin_asignar=sin_asignar,
            limit=limit,
            offset=offset,
        )

    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos.",
        ) from error


@router.get(
    "/{pedido_id}",
    summary="Consultar un pedido por su ID",
    responses={
        400: {"description": "Identificador de pedido no válido"},
        401: {"description": "Autenticación requerida o no válida"},
        403: {"description": "El pedido no pertenece al cliente"},
        404: {"description": "Pedido no encontrado"},
        500: {"description": "Error interno de base de datos"},
    },
)
def obtener_pedido(
    pedido_id: int,
    usuario: Annotated[dict, Depends(require_roles("cliente", "empleado", "admin"))],
):
    """Consulta un pedido propio o un pedido accesible para el personal."""
    try:
        pedido = ver_pedido(pedido_id)
        comprobar_acceso_pedido(usuario, pedido)
        return pedido

    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos.",
        ) from error


# ============================================================
# CREAR PEDIDO
# ============================================================


@router.post(
    "",
    status_code=201,
    summary="Crear un pedido",
    responses={
        400: {"description": "Datos del pedido no válidos"},
        401: {"description": "Autenticación requerida o no válida"},
        403: {"description": "Solo los clientes pueden crear pedidos"},
        404: {"description": "Cliente o menú no encontrado"},
        409: {"description": "Menú no disponible o conflicto al crear el pedido"},
        500: {"description": "Error interno de base de datos"},
    },
)
def crear_nuevo_pedido(
    pedido: PedidoCrear,
    usuario: Annotated[dict, Depends(require_roles("cliente"))],
):
    """Crea un pedido para el cliente autenticado, con precios calculados por el backend."""
    try:
        return crear_pedido(
            cliente_id=usuario["cliente_id"],
            menus=[menu.model_dump() for menu in pedido.menus],
        )

    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos.",
        ) from error


# ============================================================
# REGISTRAR PAGO Y NOTIFICAR AL PERSONAL
# ============================================================


@router.post(
    "/{pedido_id}/pago",
    status_code=201,
    summary="Registrar el pago simulado de un pedido",
    responses={
        400: {"description": "Datos de pago no válidos"},
        401: {"description": "Autenticación requerida o no válida"},
        403: {"description": "El pedido no pertenece al cliente"},
        404: {"description": "Pedido no encontrado"},
        409: {"description": "El pedido no admite el pago"},
        500: {"description": "Error interno de base de datos"},
    },
)
def pagar_pedido(
    pedido_id: int,
    pago: PagoCrear,
    usuario: Annotated[dict, Depends(require_roles("cliente"))],
    background_tasks: BackgroundTasks,
):
    """Registra un pago simulado para un pedido del cliente autenticado."""
    try:
        pedido = ver_pedido(pedido_id)
        comprobar_acceso_pedido(usuario, pedido)

        # Registrar el pago mediante la lógica de negocio.
        resultado = registrar_pago(
            pedido_id=pedido_id,
            metodo_pago=pago.metodo_pago,
        )

        # Notificar al personal después de completar correctamente el pago.
        background_tasks.add_task(
            notificar_pago_seguro,
            pedido_id,
        )

        return resultado

    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos.",
        ) from error


# ============================================================
# CONSULTAR PAGO
# ============================================================


@router.get(
    "/{pedido_id}/pago",
    summary="Consultar el pago de un pedido",
    responses={
        400: {"description": "Identificador de pedido no válido"},
        401: {"description": "Autenticación requerida o no válida"},
        403: {"description": "El pedido no pertenece al cliente"},
        404: {"description": "Pedido o pago no encontrado"},
        500: {"description": "Error interno de base de datos"},
    },
)
def obtener_pago_pedido(
    pedido_id: int,
    usuario: Annotated[dict, Depends(require_roles("cliente", "empleado", "admin"))],
):
    """Consulta el pago asociado a un pedido accesible para el usuario."""
    try:
        pedido = ver_pedido(pedido_id)
        comprobar_acceso_pedido(usuario, pedido)

        pagos = ver_pagos(
            pedido_id=pedido_id,
            limit=1,
            offset=0,
        )["datos"]

        if not pagos:
            raise HTTPException(
                status_code=404,
                detail="Pago no encontrado.",
            )

        return pagos[0]

    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos.",
        ) from error


# ============================================================
# CANCELAR PEDIDO
# ============================================================


@router.delete(
    "/{pedido_id}",
    summary="Cancelar un pedido pendiente",
)
def cancelar_pedido(
    pedido_id: int,
    usuario: Annotated[dict, Depends(require_roles("cliente", "admin"))],
):
    """Elimina un pedido propio pendiente o uno autorizado al administrador."""
    try:
        pedido = ver_pedido(pedido_id)
        comprobar_acceso_pedido(usuario, pedido)
        return eliminar_pedido(pedido_id)

    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos.",
        ) from error


# ============================================================
# RECLAMAR PEDIDO Y NOTIFICAR AL CLIENTE
# ============================================================


@router.patch(
    "/{pedido_id}/asignacion",
    summary="Reclamar un pedido",
)
def asignar_pedido(
    pedido_id: int,
    usuario: Annotated[dict, Depends(require_roles("empleado", "admin"))],
    background_tasks: BackgroundTasks,
):
    """Asigna un pedido al empleado autenticado."""
    try:
        resultado = reclamar_pedido(
            pedido_id=pedido_id,
            empleado_id=usuario["empleado_id"],
        )

        # Notificar al cliente tras la asignación del pedido.
        background_tasks.add_task(
            notificar_estado_seguro,
            pedido_id,
            resultado,
            "confirmado",
        )

        return resultado

    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos.",
        ) from error


# ============================================================
# FINALIZAR PEDIDO Y NOTIFICAR AL CLIENTE
# ============================================================


@router.patch(
    "/{pedido_id}/estado",
    summary="Finalizar un pedido asignado",
)
def cambiar_estado_pedido(
    pedido_id: int,
    estado: EstadoPedido,
    usuario: Annotated[dict, Depends(require_roles("empleado", "admin"))],
    background_tasks: BackgroundTasks,
):
    """Finaliza un pedido usando la identidad del empleado responsable."""
    try:
        resultado = finalizar_pedido(
            pedido_id=pedido_id,
            empleado_id=usuario["empleado_id"],
        )

        # Notificar al cliente tras finalizar correctamente el pedido.
        background_tasks.add_task(
            notificar_estado_seguro,
            pedido_id,
            resultado,
            "finalizado",
        )

        return resultado

    except ValidationError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(
            status_code=500,
            detail="Error interno de base de datos.",
        ) from error
