# ============================================================
# exceptions.py — Gestión centralizada de excepciones
# ============================================================
#
# OBJETIVO:
# Este módulo define las excepciones personalizadas del
# sistema de gestión del restaurante.
#
# Su finalidad es establecer un mecanismo común de gestión
# de errores entre el Backend y la API.
#
# CONTEXTO DEL PROYECTO:
# Uno de los requisitos del Nivel Medio es:
# "Manejo avanzado de errores con códigos HTTP apropiados".
#
# Para cumplir este requisito, separamos los errores de
# negocio de las respuestas HTTP.
#
# SEPARACIÓN DE RESPONSABILIDADES:
#
# 1. BACKEND:
#    - Detectar errores de validación.
#    - Comprobar las reglas de negocio.
#    - Detectar conflictos e inconsistencias.
#    - Lanzar las excepciones correspondientes.
#
# 2. API (FastAPI):
#    - Capturar las excepciones lanzadas por el Backend.
#    - Convertirlas en respuestas HTTP apropiadas.
#    - Comunicar el error al Frontend.
#
# 3. FRONTEND:
#    - Recibir las respuestas de la API.
#    - Mostrar mensajes comprensibles al usuario.
#
# DISEÑO:
# RestauranteError es la clase base de las excepciones
# personalizadas del proyecto.
#
# Las excepciones específicas heredarán de esta clase,
# permitiendo gestionar los errores de forma individual
# o mediante una captura común.
#
# FLUJO DE GESTIÓN DE ERRORES:
#
# Backend detecta un error
#           |
#           v
# Lanza una excepción personalizada
#           |
#           v
# API captura la excepción
#           |
#           v
# API genera una respuesta HTTP
#           |
#           v
# Frontend informa al usuario
#
# RESTRICCIONES DE DISEÑO:
# - Este módulo no debe importar FastAPI.
# - No debe establecer conexiones con MySQL.
# - No debe ejecutar consultas SQL.
# - No debe implementar operaciones CRUD.
# - No debe implementar endpoints.
# - No debe devolver directamente códigos HTTP.
#
# SEGURIDAD:
# Los mensajes enviados al usuario no deben revelar
# contraseñas, credenciales, consultas SQL ni información
# interna sensible de la base de datos.
#
# MANTENIMIENTO E INTEGRACIÓN:
# Los nombres de las excepciones forman parte del contrato
# de comunicación entre el Backend y la API.
#
# Cualquier modificación de este contrato debe coordinarse
# entre los responsables de ambos módulos.
#
# ============================================================


class ApplicationError(Exception):
    """Base de excepciones controladas de la aplicación."""

    pass


class RestauranteError(ApplicationError):
    """
    Clase base de las excepciones personalizadas
    del sistema de gestión del restaurante.

    Hereda de Exception, la clase estándar de Python.

    Permite identificar y capturar de forma conjunta
    las excepciones propias de nuestro proyecto.
    """

    pass


# ============================================================
# EXCEPCIONES ESPECÍFICAS DEL PROYECTO
# ============================================================


class ValidationError(RestauranteError):
    """
    Se produce cuando los datos recibidos no cumplen
    los requisitos de validación o las reglas de negocio.

    Ejemplos:
        - Cantidad de menús menor o igual a cero.
        - Precio negativo.
        - Pedido sin menús.

    Código HTTP recomendado: 400 (Bad Request).
    """

    pass


class NotFoundError(RestauranteError):
    """
    Se produce cuando el recurso solicitado no existe
    en la base de datos.

    Ejemplos:
        - Plato inexistente.
        - Menú inexistente.
        - Pedido no encontrado.

    Código HTTP recomendado: 404 (Not Found).
    """

    pass


class ConflictError(RestauranteError):
    """
    Se produce cuando una operación entra en conflicto
    con el estado actual de los datos.

    Ejemplos:
        - Correo electrónico duplicado.
        - Pedido ya pagado.
        - Pedido ya asignado a otro empleado.
        - Eliminación de un plato referenciado por un menú.

    Código HTTP recomendado: 409 (Conflict).
    """

    pass


class AuthenticationError(RestauranteError):
    """
    Se produce cuando no se puede verificar correctamente
    la identidad del usuario.

    Ejemplos:
        - Credenciales incorrectas.
        - Usuario no autenticado.

    Código HTTP recomendado: 401 (Unauthorized).
    """

    pass


class PermissionDeniedError(RestauranteError):
    """
    Se produce cuando un usuario autenticado no tiene
    permisos suficientes para realizar una operación.

    Ejemplos:
        - Un cliente intenta modificar un menú.
        - Un empleado sin permisos intenta realizar
          el cierre de caja diario.

    Código HTTP recomendado: 403 (Forbidden).
    """

    pass


class DatabaseError(RestauranteError):
    """
    Se produce cuando ocurre un error interno inesperado
    relacionado con la base de datos.

    Ejemplos:
        - Fallo de conexión con MySQL.
        - Error inesperado durante una consulta.
        - Fallo durante una transacción.

    Los detalles técnicos deben gestionarse internamente
    y no deben exponerse al usuario final.

    Código HTTP recomendado: 500 (Internal Server Error).
    """

    pass


# Compatibilidad con la arquitectura inicial del proyecto.
ResourceNotFoundError = NotFoundError


class BusinessRuleError(RestauranteError):
    """Una regla de negocio impide completar la operación."""

    pass
