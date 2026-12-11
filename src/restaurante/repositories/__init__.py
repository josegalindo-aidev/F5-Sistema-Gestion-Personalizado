# ============================================================
# crud.py — Operaciones CRUD y lógica de negocio
# ============================================================
#
# OBJETIVO:
# Centralizar las operaciones de consulta, creación,
# modificación y eliminación de datos del restaurante.
#
# RESPONSABILIDADES:
# - Ejecutar consultas SQL parametrizadas.
# - Validar los datos recibidos.
# - Garantizar el cumplimiento de las reglas de negocio.
# - Gestionar transacciones mediante commit() y rollback().
# - Gestionar el filtrado y la paginación de resultados.
# - Proporcionar datos para la exportación a CSV.
# - Lanzar las excepciones personalizadas del proyecto.
# - Cerrar los cursores y las conexiones después de su uso.
#
# INTEGRACIÓN:
# Las funciones de este módulo serán utilizadas por la API.
# La API no debe duplicar las consultas SQL ni la lógica
# de negocio implementada en este módulo.
#
# Las funciones devolverán datos de Python o lanzarán
# excepciones personalizadas cuando corresponda.
#
# RESTRICCIONES DE DISEÑO:
# - No importar FastAPI.
# - No implementar endpoints ni respuestas HTTP.
# - No utilizar input() para solicitar datos al usuario.
# - No utilizar print() como mecanismo de retorno.
# - No incluir credenciales de conexión directamente.
# - Respetar la estructura definida en database/schema.sql.
#
# DEPENDENCIAS:
# backend.database: conexión centralizada a MySQL.
# backend.exceptions: excepciones personalizadas.
#
# ============================================================

# Interfaz pública: conserva los imports existentes de backend.crud.

from .caja import cierre_caja
from .clientes import (
    actualizar_cliente,
    eliminar_cliente,
    registrar_cliente,
    ver_cliente,
    ver_clientes,
)
from .empleados import (
    actualizar_empleado,
    eliminar_empleado,
    registrar_empleado,
    ver_empleado,
    ver_empleados,
)
from .exportacion import (
    exportar_cierre_caja,
    exportar_pagos,
    exportar_pedidos,
)
from .menus import (
    actualizar_menu,
    crear_menu,
    eliminar_menu,
    ver_menu,
    ver_menus,
)
from .pagos import registrar_pago, ver_pago, ver_pagos
from .pedidos import (
    crear_pedido,
    eliminar_pedido,
    finalizar_pedido,
    reclamar_pedido,
    ver_pedido,
    ver_pedidos,
)
from .platos import (
    actualizar_plato,
    crear_plato,
    eliminar_plato,
    ver_plato,
    ver_platos,
)
from .usuarios import ver_roles, ver_usuario, ver_usuarios

__all__ = [
    "ver_platos",
    "ver_plato",
    "crear_plato",
    "actualizar_plato",
    "eliminar_plato",
    "ver_menus",
    "ver_menu",
    "crear_menu",
    "actualizar_menu",
    "eliminar_menu",
    "ver_clientes",
    "ver_cliente",
    "registrar_cliente",
    "actualizar_cliente",
    "eliminar_cliente",
    "ver_empleados",
    "ver_empleado",
    "registrar_empleado",
    "actualizar_empleado",
    "eliminar_empleado",
    "ver_usuarios",
    "ver_usuario",
    "ver_roles",
    "ver_pedidos",
    "ver_pedido",
    "crear_pedido",
    "eliminar_pedido",
    "reclamar_pedido",
    "finalizar_pedido",
    "ver_pagos",
    "ver_pago",
    "registrar_pago",
    "cierre_caja",
    "exportar_pedidos",
    "exportar_pagos",
    "exportar_cierre_caja",
]
