"""Registro de actividad de la aplicación: consola y archivo en `log/`."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from restaurante.core.config import DEFAULT_LOG_LEVEL, settings

ARCHIVO = "app.log"
TAMANO_MAXIMO = 1_000_000
COPIAS = 3
FORMATO = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def configurar_logging(directorio: str | None = None, nivel: str | None = None) -> logging.Logger:
    """Configura el logger `restaurante`, del que cuelgan los de todos los módulos.

    Se puede llamar varias veces: sustituye los destinos en lugar de duplicarlos.
    Si el directorio no se puede escribir, se registra solo en consola.
    """
    logger = logging.getLogger("restaurante")
    for anterior in list(logger.handlers):
        logger.removeHandler(anterior)
        anterior.close()

    nivel = (nivel or settings.LOG_LEVEL).upper()
    logger.setLevel(nivel if nivel in logging.getLevelNamesMapping() else DEFAULT_LOG_LEVEL)

    formato = logging.Formatter(FORMATO)
    consola = logging.StreamHandler()
    consola.setFormatter(formato)
    logger.addHandler(consola)

    carpeta = Path(directorio or settings.LOG_DIR)
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        archivo = RotatingFileHandler(
            carpeta / ARCHIVO, maxBytes=TAMANO_MAXIMO, backupCount=COPIAS, encoding="utf-8"
        )
    except OSError:
        logger.warning("No se puede escribir en %s; se registra solo en consola.", carpeta)
    else:
        archivo.setFormatter(formato)
        logger.addHandler(archivo)

    return logger
