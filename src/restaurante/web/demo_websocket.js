
// ============================================================
// WEBSOCKET DEMO - LOGIN AND REAL-TIME NOTIFICATIONS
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

let accessToken = null;


// ============================================================
// 01. DISPLAY MESSAGES
// ============================================================

function addMessage(message) {

    const time = new Date().toLocaleTimeString();

    messages.textContent += `\n[${time}] ${message}`;

    messages.scrollTop = messages.scrollHeight;
}

// Display available actions according to the user role.
function showDemoActions(user) {

    document.getElementById("demo-actions").hidden = false;

    document.getElementById("cliente-actions").hidden =
        user.rol !== "cliente";

    document.getElementById("personal-actions").hidden =
        !["empleado", "admin"].includes(user.rol);
}
// ============================================================
// 02. LOGIN
// ============================================================

loginForm.addEventListener("submit", async (event) => {

    event.preventDefault();

    loginButton.disabled = true;

    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    messages.textContent = "";
    authStatus.textContent = "Autenticando...";

    try {

        // Obtain the access token.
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

        // Obtain the authenticated user identity.
        const userResponse = await fetch("/auth/me", {
            headers: {
                "Authorization": `Bearer ${accessToken}`
            }
        });

        if (!userResponse.ok) {
            throw new Error("No se pudo obtener la identidad.");
        }

        const user = await userResponse.json();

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
        showDemoActions(user);

        loginForm.reset();

        addMessage(`Usuario identificado: ${user.rol}`);

        connectWebSocket();

    } catch (error) {

        accessToken = null;

        authStatus.textContent = "Error de autenticación";
        authStatus.style.color = "red";

        addMessage(`ERROR: ${error.message}`);

    } finally {

        loginButton.disabled = false;
    }
});


// ============================================================
// 03. CONNECT WEBSOCKET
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

            if (message.tipo === "conexion_exitosa") {

                wsStatus.textContent = "Conectado";
                wsStatus.style.color = "green";

                addMessage("Identidad WebSocket confirmada.");
                addMessage(`Rol: ${message.rol}`);

            } else {

                addMessage(JSON.stringify(message));
            }
        },

        onClose: (event) => {

            wsStatus.textContent = "Desconectado";
            wsStatus.style.color = "red";

            addMessage(`Conexión cerrada. Código: ${event.code}`);
        },

        onError: () => {

            addMessage("ERROR: comunicación WebSocket.");
        }
    });
}


// ============================================================
// 04. LOGOUT
// ============================================================

logoutButton.addEventListener("click", () => {

    wsClient.disconnect();

    accessToken = null;

    loginSection.hidden = false;
    userSection.hidden = true;
    document.getElementById("demo-actions").hidden = true;

    authStatus.textContent = "No autenticado";
    authStatus.style.color = "";

    wsStatus.textContent = "Desconectado";
    wsStatus.style.color = "";

    messages.textContent = "Sesión cerrada.";

    loginForm.reset();
});
// ============================================================
// 05. BUSINESS EVENT SIMULATION
// ============================================================

// Send an authenticated request to the demo API.
async function sendDemoEvent(url) {

    try {

        const response = await fetch(url, {
            method: "POST",
            headers: {
                "Authorization": `Bearer ${accessToken}`
            }
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();

        addMessage(data.mensaje);

    } catch (error) {

        addMessage(`ERROR: ${error.message}`);
    }
}
// Simulate a successful payment.
document.getElementById("pago-button")
    .addEventListener("click", async () => {

        const pedidoId = Number(
            document.getElementById("pedido-id").value
        );

        if (!Number.isSafeInteger(pedidoId) || pedidoId <= 0) {
            addMessage("Pedido ID no válido.");
            return;
        }

        await sendDemoEvent(`/demo/ws/pago/${pedidoId}`);
    });
    // Simulate order confirmation.
document.getElementById("confirmar-button")
    .addEventListener("click", async () => {

        const pedidoId = Number(
            document.getElementById("pedido-id").value
        );

        const clienteId = Number(
            document.getElementById("cliente-id").value
        );

        if (!Number.isSafeInteger(pedidoId) || pedidoId <= 0 ||
            !Number.isSafeInteger(clienteId) || clienteId <= 0) {

            addMessage("Pedido ID o Cliente ID no válido.");
            return;
        }

        await sendDemoEvent(
            `/demo/ws/confirmar/${pedidoId}/${clienteId}`
        );
    });


// Simulate order completion.
document.getElementById("finalizar-button")
    .addEventListener("click", async () => {

        const pedidoId = Number(
            document.getElementById("pedido-id").value
        );

        const clienteId = Number(
            document.getElementById("cliente-id").value
        );

        if (!Number.isSafeInteger(pedidoId) || pedidoId <= 0 ||
            !Number.isSafeInteger(clienteId) || clienteId <= 0) {

            addMessage("Pedido ID o Cliente ID no válido.");
            return;
        }

        await sendDemoEvent(
            `/demo/ws/finalizar/${pedidoId}/${clienteId}`
        );
    });