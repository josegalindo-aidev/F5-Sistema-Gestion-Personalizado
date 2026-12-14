// ============================================================
// WEBSOCKET CLIENT - REUSABLE COMMUNICATION COMPONENT
// ============================================================

class WebSocketClient {

    constructor() {
        this.socket = null;
    }

    // Establish a connection and authenticate the user.
    connect(token, callbacks = {}) {

        this.disconnect();

        const protocol =
            window.location.protocol === "https:"
                ? "wss:"
                : "ws:";

        const url =
            `${protocol}//${window.location.host}/ws`;

        const socket = new WebSocket(url);
        this.socket = socket;

        socket.onopen = () => {
            if (this.socket !== socket) return;

            socket.send(token);

            callbacks.onOpen?.();
        };

        socket.onmessage = (event) => {
            if (this.socket !== socket) return;

            let message;

            try {
                message = JSON.parse(event.data);
            } catch {
                callbacks.onError?.("Mensaje no válido");
                return;
            }

            callbacks.onMessage?.(message);
        };

        socket.onclose = (event) => {
            if (this.socket !== socket) return;

            this.socket = null;

            callbacks.onClose?.(event);
        };

        socket.onerror = (error) => {
            if (this.socket !== socket) return;

            callbacks.onError?.(error);
        };
    }

    // Close the active connection.
    disconnect() {

        if (this.socket) {
            const socket = this.socket;
            this.socket = null;
            socket.close();
        }
    }

    // Check whether the transport connection is open.
    isConnected() {

        return this.socket?.readyState === WebSocket.OPEN;
    }
}