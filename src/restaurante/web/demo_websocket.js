// ============================================================
// WEBSOCKET - REAL BUSINESS OPERATIONS
// ============================================================

const wsClient = new WebSocketClient();

const loginForm = document.getElementById("login-form");
const loginSection = document.getElementById("login-section");
const userSection = document.getElementById("user-section");

const authStatus = document.getElementById("auth-status");
const wsStatus = document.getElementById("ws-status");
const messages = document.getElementById("messages");

const logoutButton = document.getElementById("logout-button");
const loginButton = loginForm.querySelector("button[type='submit']");

const pedidoInput = document.getElementById("pedido-id");
const clienteActions = document.getElementById("cliente-actions");

let accessToken = null;
let currentUser = null;


// ============================================================
// 01. DISPLAY MESSAGES
// ============================================================

function addMessage(message) {
    const time = new Date().toLocaleTimeString();

    messages.textContent += `\n[${time}] ${message}`;

    messages.scrollTop = messages.scrollHeight;
}


// ============================================================
// 02. PREPARE BUSINESS INTERFACE
// ============================================================

pedidoInput.value = "";

const clienteIdInput = document.getElementById("cliente-id");

if (clienteIdInput) {
    clienteIdInput.hidden = true;
}

const clienteIdLabel = document.querySelector('label[for="cliente-id"]');

if (clienteIdLabel) {
    clienteIdLabel.hidden = true;
}

// Change the old simulation heading.

document.querySelectorAll("h2, h3").forEach((heading) => {
    if (heading.textContent.trim() === "Simulación de eventos") {
        heading.textContent = "Gestión de pedidos";
    }
});

// Add real order creation controls.

const orderControls = document.createElement("div");

orderControls.innerHTML = `
    <label for="menu-id">Menú ID</label>
    <input type="number" id="menu-id" min="1" value="1">

    <label for="cantidad-menu">Cantidad</label>
    <input type="number" id="cantidad-menu" min="1" value="1">

    <button type="button" id="crear-pedido-button">
        Crear pedido
    </button>
`;

clienteActions.prepend(orderControls);

const crearPedidoButton = document.getElementById("crear-pedido-button");
const pagoButton = document.getElementById("pago-button");
const confirmarButton = document.getElementById("confirmar-button");
const finalizarButton = document.getElementById("finalizar-button");

pagoButton.textContent = "Registrar pago (simulado)";
confirmarButton.textContent = "Reclamar pedido";
finalizarButton.textContent = "Finalizar pedido";

function showDemoActions(user) {
    document.getElementById("demo-actions").hidden = false;

    clienteActions.hidden = user.rol !== "cliente";

    document.getElementById("personal-actions").hidden =
        !["empleado", "admin"].includes(user.rol);
}


// ============================================================
// 03. LOGIN
// ============================================================

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    loginButton.disabled = true;

    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    messages.textContent = "";
    authStatus.textContent = "Autenticando...";

    try {
        const formData = new URLSearchParams();

        formData.append("username", email);
        formData.append("password", password);

        const response = await fetch("/auth/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded"
            },
            body: formData
        });

        if (!response.ok) {
            throw new Error(
                response.status === 401
                    ? "Email o contraseña incorrectos."
                    : "No se pudo iniciar sesión."
            );
        }

        const data = await response.json();

        accessToken = data.access_token;

        addMessage("Inicio de sesión correcto.");

        const userResponse = await fetch("/auth/me", {
            headers: {
                "Authorization": `Bearer ${accessToken}`
            }
        });

        if (!userResponse.ok) {
            throw new Error("No se pudo obtener la identidad.");
        }

        const user = await userResponse.json();

        currentUser = user;

        document.getElementById("user-email").textContent =
            user.email;

        document.getElementById("user-role").textContent =
            user.rol;

        document.getElementById("user-id").textContent =
            user.usuario_id;

        authStatus.textContent = "Autenticado";
        authStatus.style.color = "green";

        loginSection.hidden = true;
        userSection.hidden = false;

        pedidoInput.value = "";

        showDemoActions(user);

        loginForm.reset();

        addMessage(`Usuario identificado: ${user.rol}`);

        connectWebSocket();

    } catch (error) {
        accessToken = null;
        currentUser = null;

        authStatus.textContent = "Error de autenticación";
        authStatus.style.color = "red";

        addMessage(`ERROR: ${error.message}`);

    } finally {
        loginButton.disabled = false;
    }
});


// ============================================================
// 04. CONNECT WEBSOCKET
// ============================================================

function connectWebSocket() {
    wsStatus.textContent = "Conectando...";
    wsStatus.style.color = "orange";

    wsClient.connect(accessToken, {

        onOpen: () => {
            wsStatus.textContent = "Validando identidad...";

            addMessage("Conexión WebSocket establecida.");
        },

        onMessage: (message) => {

            switch (message.tipo) {

                case "conexion_exitosa":
                    wsStatus.textContent = "Conectado";
                    wsStatus.style.color = "green";

                    addMessage("Identidad WebSocket confirmada.");
                    addMessage(`Rol: ${message.rol}`);
                    break;

                case "pedido_pagado":
                    addMessage(
                        `Nuevo pedido pagado: #${message.pedido_id}`
                    );

                    // Select the received order if no order is selected.
                    if (
                        ["empleado", "admin"].includes(currentUser?.rol)
                        && !pedidoInput.value
                    ) {
                        pedidoInput.value = message.pedido_id;
                    }

                    break;

                case "pedido_confirmado":
                    addMessage(
                        `El personal ha aceptado tu pedido #${message.pedido_id}.`
                    );
                    break;

                case "pedido_finalizado":
                    addMessage(
                        `Tu pedido #${message.pedido_id} ha finalizado.`
                    );
                    break;

                default:
                    addMessage(JSON.stringify(message));
            }
        },

        onClose: (event) => {
            wsStatus.textContent = "Desconectado";
            wsStatus.style.color = "red";

            addMessage(
                `Conexión cerrada. Código: ${event.code}`
            );
        },

        onError: () => {
            addMessage("ERROR: comunicación WebSocket.");
        }
    });
}


// ============================================================
// 05. LOGOUT
// ============================================================

logoutButton.addEventListener("click", () => {
    wsClient.disconnect();

    accessToken = null;
    currentUser = null;

    loginSection.hidden = false;
    userSection.hidden = true;

    document.getElementById("demo-actions").hidden = true;

    authStatus.textContent = "No autenticado";
    authStatus.style.color = "";

    wsStatus.textContent = "Desconectado";
    wsStatus.style.color = "";

    pedidoInput.value = "";

    messages.textContent = "Sesión cerrada.";

    loginForm.reset();
});


// ============================================================
// 06. AUTHENTICATED BUSINESS API
// ============================================================

async function requestBusiness(url, method, body = null) {

    if (!accessToken) {
        throw new Error("Debes iniciar sesión.");
    }

    const headers = {
        "Authorization": `Bearer ${accessToken}`
    };

    const options = {
        method: method,
        headers: headers
    };

    if (body !== null) {
        headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(body);
    }

    const response = await fetch(url, options);

    const data = await response.json().catch(() => null);

    if (!response.ok) {
        const detail = data?.detail;

        const message = typeof detail === "string"
            ? detail
            : detail
                ? JSON.stringify(detail)
                : `HTTP ${response.status}`;

        throw new Error(message);
    }

    return data;
}


function getPedidoId() {
    const pedidoId = Number(pedidoInput.value);

    if (!Number.isSafeInteger(pedidoId) || pedidoId <= 0) {
        throw new Error("Pedido ID no válido.");
    }

    return pedidoId;
}


async function executeAction(button, action) {
    button.disabled = true;

    try {
        await action();
    } catch (error) {
        addMessage(`ERROR: ${error.message}`);
    } finally {
        button.disabled = false;
    }
}


// ============================================================
// 07. CLIENTE - CREATE REAL ORDER
// ============================================================

crearPedidoButton.addEventListener("click", async () => {

    await executeAction(crearPedidoButton, async () => {

        const menuId = Number(
            document.getElementById("menu-id").value
        );

        const cantidad = Number(
            document.getElementById("cantidad-menu").value
        );

        if (!Number.isSafeInteger(menuId) || menuId <= 0) {
            throw new Error("Menú ID no válido.");
        }

        if (!Number.isSafeInteger(cantidad) || cantidad <= 0) {
            throw new Error("Cantidad no válida.");
        }

        const pedido = await requestBusiness(
            "/pedidos",
            "POST",
            {
                menus: [
                    {
                        menu_id: menuId,
                        cantidad: cantidad
                    }
                ]
            }
        );

        if (pedido?.pedido_id) {
            pedidoInput.value = pedido.pedido_id;

            addMessage(
                `Pedido #${pedido.pedido_id} creado correctamente.`
            );
        } else {
            addMessage("Pedido creado correctamente.");
        }

        addMessage(JSON.stringify(pedido));
    });
});


// ============================================================
// 08. CLIENTE - REGISTER PAYMENT
// ============================================================

pagoButton.addEventListener("click", async () => {

    await executeAction(pagoButton, async () => {

        const pedidoId = getPedidoId();

        const resultado = await requestBusiness(
            `/pedidos/${pedidoId}/pago`,
            "POST",
            {
                metodo_pago: "tarjeta"
            }
        );

        addMessage(
            `Pago del pedido #${pedidoId} registrado correctamente.`
        );

        addMessage(JSON.stringify(resultado));
    });
});


// ============================================================
// 09. PERSONAL - CLAIM ORDER
// ============================================================

confirmarButton.addEventListener("click", async () => {

    await executeAction(confirmarButton, async () => {

        const pedidoId = getPedidoId();

        const resultado = await requestBusiness(
            `/pedidos/${pedidoId}/asignacion`,
            "PATCH"
        );

        addMessage(
            `Pedido #${pedidoId} asignado correctamente.`
        );

        addMessage(JSON.stringify(resultado));
    });
});


// ============================================================
// 10. PERSONAL - FINISH ORDER
// ============================================================

finalizarButton.addEventListener("click", async () => {

    await executeAction(finalizarButton, async () => {

        const pedidoId = getPedidoId();

        const resultado = await requestBusiness(
            `/pedidos/${pedidoId}/estado`,
            "PATCH",
            {
                estado: "finalizado"
            }
        );

        addMessage(
            `Pedido #${pedidoId} finalizado correctamente.`
        );

        addMessage(JSON.stringify(resultado));
    });
});