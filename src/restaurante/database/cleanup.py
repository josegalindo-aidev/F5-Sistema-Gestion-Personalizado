"""Limpieza de recursos de MySQL tras cerrar una transacción."""

import logging

import mysql.connector

logger = logging.getLogger(__name__)


def limpiar_sin_interrumpir(accion, descripcion):
    """
    Ejecuta una tarea de limpieza y registra, sin propagar,
    los errores de MySQL.

    La transacción ya está confirmada o revertida: un fallo
    posterior no debe cambiar el resultado de la operación.
    """

    try:
        accion()
    except mysql.connector.Error:
        logger.warning("No se ha podido %s.", descripcion, exc_info=True)
