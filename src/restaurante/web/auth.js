
// ============================================================
// AUTH.JS - AUTHENTICATION FRONTEND
// ============================================================
//
// RESPONSIBILITIES:
// - Customer registration
// - User login
// - Session management
// - Role-based navigation
// - Logout
//
// Business validation and security remain in the Backend.
//
// ============================================================


// ============================================================
// MODULE 01 - CUSTOMER REGISTRATION
// ============================================================


// ------------------------------------------------------------
// 01.01 - Register a customer through the API
// ------------------------------------------------------------

async function registerCustomer(customerData) {

  const response = await fetch("/clientes", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Accept": "application/json"
    },
    body: JSON.stringify(customerData)
  });

  // Handle unsuccessful HTTP responses.

  if (!response.ok) {

    const errorData = await response.json().catch(() => null);

    switch (response.status) {

      case 400:
        throw new Error(
          typeof errorData?.detail === "string"
            ? errorData.detail
            : "Los datos introducidos no son válidos."
        );

      case 409:
        throw new Error(
          "El correo electrónico ya está registrado."
        );

      case 422:
        throw new Error(
          "Revisa los datos del formulario."
        );

      case 500:
        throw new Error(
          "Error interno del servidor. Inténtalo de nuevo."
        );

      default:
        throw new Error(
          "No se ha podido completar el registro."
        );
    }
  }

  return await response.json();
}


// ------------------------------------------------------------
// 01.02 - Handle the registration form
// ------------------------------------------------------------

async function handleRegister(event) {

  // Prevent the browser from submitting the form automatically.

  event.preventDefault();

  const form = event.currentTarget;

  const errorMessage =
    document.getElementById("registerError");

  const successMessage =
    document.getElementById("registerSuccess");

  const registerButton =
    document.getElementById("registerButton");

  // Clear previous messages.

  errorMessage.textContent = "";
  successMessage.textContent = "";

  // Read form values.

  const nombre =
    document.getElementById("nombre").value.trim();

  const apellido =
    document.getElementById("apellido").value.trim();

  const email =
    document.getElementById("email").value.trim().toLowerCase();

  const telefono =
    document.getElementById("telefono").value.trim();

  const password =
    document.getElementById("password").value;

  const confirmPassword =
    document.getElementById("confirmPassword").value;

  // Validate required fields.

  if (!nombre || !apellido || !email || !password.trim()) {

    errorMessage.textContent =
      "Completa todos los campos obligatorios.";

    return;
  }

  // Validate password length.

  if (password.length < 15 || password.length > 128) {

    errorMessage.textContent =
      "La contraseña debe contener entre 15 y 128 caracteres.";

    return;
  }

  // Check that both passwords match.

  if (password !== confirmPassword) {

    errorMessage.textContent =
      "Las contraseñas no coinciden.";

    return;
  }

  // Build the request body according to the existing API contract.

  const customerData = {
    nombre: nombre,
    apellido: apellido,
    email: email,
    password: password,
    telefono: telefono || null
  };

  // Prevent duplicate submissions while the request is running.

  registerButton.disabled = true;
  registerButton.textContent = "Registrando...";

  try {

    await registerCustomer(customerData);

    // Registration does not automatically start a session.

    successMessage.textContent =
      "Cuenta creada correctamente. Ya puedes iniciar sesión.";

    // Clear the form, including both password fields.

    form.reset();

  } catch (error) {

    errorMessage.textContent =
      error instanceof TypeError
        ? "No se ha podido conectar con el servidor."
        : error.message;

  } finally {

    registerButton.disabled = false;
    registerButton.textContent = "Crear cuenta";
  }
}






// ============================================================
// MODULE 02 - USER LOGIN
// ============================================================


// ------------------------------------------------------------
// 02.01 - Authenticate a user through the API
// ------------------------------------------------------------

async function loginUser(email, password) {

  // The login endpoint expects form-encoded data, not JSON.

  const body = new URLSearchParams();

  body.append("username", email);
  body.append("password", password);

  const response = await fetch("/auth/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
      "Accept": "application/json"
    },
    body: body
  });

  if (!response.ok) {

    switch (response.status) {

      case 400:
      case 422:
        throw new Error(
          "Revisa los datos introducidos."
        );

      case 401:
        throw new Error(
          "Email o contraseña incorrectos."
        );

      case 500:
        throw new Error(
          "Error interno del servidor."
        );

      default:
        throw new Error(
          "No se ha podido iniciar sesión."
        );
    }
  }

  const data = await response.json();

  if (typeof data.access_token !== "string" ||
      !data.access_token) {

    throw new Error(
      "El servidor no ha devuelto un token válido."
    );
  }

  return data.access_token;
}


// ------------------------------------------------------------
// 02.02 - Retrieve the authenticated user's identity
// ------------------------------------------------------------

async function getCurrentUser(token) {

  const response = await fetch("/auth/me", {
    method: "GET",
    headers: {
      "Authorization": `Bearer ${token}`,
      "Accept": "application/json"
    }
  });

  if (!response.ok) {

    if (response.status === 401) {

        clearSession();

        throw new Error(
         "La sesión no es válida o ha caducado."
        );
    }

    throw new Error(
      "No se ha podido consultar la identidad del usuario."
    );
  }

  const user = await response.json();

  const validRoles = ["cliente", "empleado", "admin"];

  if (!validRoles.includes(user.rol)) {
    throw new Error(
      "El rol del usuario no es válido."
    );
  }

  return user;
}


// ------------------------------------------------------------
// 02.03 - Handle the login form
// ------------------------------------------------------------

async function handleLogin(event) {

  event.preventDefault();

  const form = event.currentTarget;

  const errorMessage =
    document.getElementById("loginError");

  const successMessage =
    document.getElementById("loginSuccess");

  const loginButton =
    document.getElementById("loginButton");

  errorMessage.textContent = "";
  successMessage.textContent = "";

  const email =
    document.getElementById("email").value.trim().toLowerCase();

  const password =
    document.getElementById("password").value;

  if (!email || !password.trim()) {

    errorMessage.textContent =
      "Introduce tu correo electrónico y contraseña.";

    return;
  }

  loginButton.disabled = true;
  loginButton.textContent = "Iniciando sesión...";

  try {

    // Step 1: Obtain the access token.

    const token = await loginUser(email, password);

    // Step 2: Retrieve the authenticated identity.

    const user = await getCurrentUser(token);

    // Step 3: Save the authenticated session.

    saveSession(token);

    // Navigate to the appropriate page after authentication.

    form.reset();

    redirectByRole(user);


  } catch (error) {

    errorMessage.textContent =
      error instanceof TypeError
        ? "No se ha podido conectar con el servidor."
        : error.message;

  } finally {

    loginButton.disabled = false;
    loginButton.textContent = "Iniciar sesión";
  }
}



// ============================================================
// MODULE 03 - SESSION MANAGEMENT
// ============================================================

const ACCESS_TOKEN_KEY = "restaurante_access_token";


// ------------------------------------------------------------
// 03.01 - Save the access token
// ------------------------------------------------------------

function saveSession(token) {

  sessionStorage.setItem(
    ACCESS_TOKEN_KEY,
    token
  );
}


// ------------------------------------------------------------
// 03.02 - Retrieve the access token
// ------------------------------------------------------------

function getAccessToken() {

  return sessionStorage.getItem(
    ACCESS_TOKEN_KEY
  );
}


// ------------------------------------------------------------
// 03.03 - Clear the current session
// ------------------------------------------------------------

function clearSession() {

  sessionStorage.removeItem(
    ACCESS_TOKEN_KEY
  );
}


// ------------------------------------------------------------
// 03.04 - Restore and validate the current session
// ------------------------------------------------------------

async function restoreSession() {

  const token = getAccessToken();

  if (!token) {
    return null;
  }

  return await getCurrentUser(token);
}


// ============================================================
// MODULE 04 - ROLE-BASED NAVIGATION
// ============================================================

function redirectByRole(user) {

  switch (user.rol) {

    case "cliente":
      window.location.replace("/web/menus.html");
      break;

    case "empleado":
    case "admin":
      window.location.replace("/web/");
      break;

    default:
      clearSession();
      window.location.replace("/web/login.html");
  }
}



// ============================================================
// MODULE 05 - ACCESS CONTROL
// ============================================================


// ------------------------------------------------------------
// 05.01 - Require an authenticated and authorized user
// ------------------------------------------------------------

async function requireAuth(allowedRoles = []) {

  // Check whether an access token exists.

  const token = getAccessToken();

  if (!token) {

    window.location.replace("/web/login.html");

    return null;
  }

  try {

    // Validate the session through the Backend.

    const user = await restoreSession();

    if (!user) {

      window.location.replace("/web/login.html");

      return null;
    }

    // Check whether the current role is allowed.

    if (
      allowedRoles.length > 0 &&
      !allowedRoles.includes(user.rol)
    ) {

      redirectByRole(user);

      return null;
    }

    return user;

  } catch (error) {

    // Invalid or expired tokens are cleared by getCurrentUser().

    if (!getAccessToken()) {

      window.location.replace("/web/login.html");

      return null;
    }

    // Do not grant access if the server cannot validate the session.

    throw error;
  }
}


// ============================================================
// MODULE 06 - ROLE-BASED INTERFACE
// ============================================================

function applyRoleVisibility(user) {
  const elements = document.querySelectorAll("[data-roles]");

  for (const element of elements) {
    const allowedRoles = element.dataset.roles
      .trim()
      .split(/\s+/);

    const allowed = allowedRoles.includes(user.rol);

    element.hidden = !allowed;
    element.style.display = allowed ? "" : "none";
  }
}

// ============================================================
// MODULE 07 - LOGOUT
// ============================================================

function logout() {
  clearSession();
  window.location.replace("/web/login.html");
}


// ============================================================
// MODULE 00 - INITIALIZATION
// ============================================================

document.addEventListener("DOMContentLoaded", () => {

  // Registration page.
  const registerForm = document.getElementById("registerForm");

  if (registerForm) {
    registerForm.addEventListener("submit", handleRegister);
  }

  // Login page.
  const loginForm = document.getElementById("loginForm");

  if (loginForm) {
    loginForm.addEventListener("submit", handleLogin);
  }

  // Logout button.
  const logoutButton = document.getElementById("logoutButton");

  if (logoutButton) {
    logoutButton.addEventListener("click", logout);
  }

});



// ============================================================
// MODULE 08 - BROWSER HISTORY PROTECTION
// ============================================================

window.addEventListener("pageshow", (event) => {
  if (event.persisted) {
    window.location.reload();
  }
});



// ============================================================
// MODULE 09 - AUTOMATIC SESSION EXPIRATION
// ============================================================

let sessionExpirationTimer = null;

function scheduleSessionExpiration() {
  clearTimeout(sessionExpirationTimer);

  const token = getAccessToken();

  if (!token) return;

  try {
    const encodedPayload = token.split(".")[1];

    const payload = JSON.parse(
      atob(
        encodedPayload
          .replace(/-/g, "+")
          .replace(/_/g, "/")
      )
    );

    if (!Number.isFinite(payload.exp)) {
      logout();
      return;
    }

    const remainingTime = payload.exp * 1000 - Date.now();

    if (remainingTime <= 0) {
      logout();
      return;
    }

    sessionExpirationTimer = setTimeout(() => {
      logout();
    }, remainingTime);

  } catch (error) {
    logout();
  }
}

document.addEventListener(
  "DOMContentLoaded",
  scheduleSessionExpiration
);

// Recheck expiration when returning to the browser tab.

document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    scheduleSessionExpiration();
  }
});
