# ============================================================
# MANAGER - GESTIÓN DE CONEXIONES WEBSOCKET
# ============================================================
#
# OBJETIVO:
# Gestionar las conexiones activas y distribuir
# notificaciones en tiempo real.
#
# RESPONSABILIDADES:
# 1. Registrar conexiones autenticadas.
# 2. Eliminar conexiones desconectadas.
# 3. Notificar al personal del restaurante.
# 4. Notificar a un cliente determinado.
#
# No contiene lógica de negocio ni consultas SQL.
#
# ============================================================

from fastapi import WebSocket


class ConnectionManager:

    def __init__(self) -> None:

        # Conexiones de empleados y administradores.
        self.personal_connections: set[WebSocket] = set()

        # Conexiones agrupadas por cliente_id.
        self.cliente_connections: dict[int, set[WebSocket]] = {}

    # ========================================================
    # 01. REGISTRAR CONEXIÓN
    # ========================================================

    async def connect(
        self,
        websocket: WebSocket,
        identidad: dict,
    ) -> None:

        rol = identidad["rol"]

        if rol in ("empleado", "admin"):
            self.personal_connections.add(websocket)

        elif rol == "cliente":
            cliente_id = identidad["cliente_id"]

            if cliente_id is None:
                raise ValueError("Cliente sin identificador.")


            self.cliente_connections.setdefault(
                cliente_id, set()
            ).add(websocket)

        else:
            raise ValueError("Rol no válido.")

    # ========================================================
    # 02. ELIMINAR CONEXIÓN
    # ========================================================

    def disconnect(self, websocket: WebSocket) -> None:

        self.personal_connections.discard(websocket)

        for cliente_id, conexiones in list(
            self.cliente_connections.items()
        ):
            conexiones.discard(websocket)

            if not conexiones:
                del self.cliente_connections[cliente_id]

    # ========================================================
    # 03. NOTIFICAR AL PERSONAL
    # ========================================================

    async def broadcast_personal(self, mensaje: dict) -> None:

        for websocket in list(self.personal_connections):

            try:
                await websocket.send_json(mensaje)

            except Exception:
                self.disconnect(websocket)

    # ========================================================
    # 04. NOTIFICAR A UN CLIENTE
    # ========================================================

    async def send_cliente(
        self,
        cliente_id: int,
        mensaje: dict,
    ) -> None:

        conexiones = self.cliente_connections.get(
            cliente_id, set()
        )

        for websocket in list(conexiones):

            try:
                await websocket.send_json(mensaje)

            except Exception:
                self.disconnect(websocket)


# Instancia compartida del gestor de conexiones.
manager = ConnectionManager()