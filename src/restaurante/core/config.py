"""Configuración centralizada de la aplicación."""

import os

from dotenv import load_dotenv

load_dotenv(interpolate=False)

APP_NAME = "Sistema de Gestión Personalizado"
DEFAULT_ENVIRONMENT = "development"
DEFAULT_LOG_LEVEL = "INFO"
DEFAULT_LOG_DIR = "log"


class Settings:
    # ========================================================
    # REGISTRO DE ACTIVIDAD
    # ========================================================

    LOG_LEVEL = os.getenv("LOG_LEVEL", DEFAULT_LOG_LEVEL)
    LOG_DIR = os.getenv("LOG_DIR", DEFAULT_LOG_DIR)

    # ========================================================
    # CONFIGURACIÓN DE BASE DE DATOS
    # ========================================================

    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_NAME = os.getenv("DB_NAME")

    # ========================================================
    # CONFIGURACIÓN DE SEGURIDAD — JWT
    # ========================================================

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

    JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))


settings = Settings()
