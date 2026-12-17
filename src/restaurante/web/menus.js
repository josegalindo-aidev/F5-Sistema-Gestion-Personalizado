(async () => {

  // ============================================================
  // 01. AUTENTICACIÓN
  // ============================================================

  const authStatus = document.querySelector("#auth-status");

  let currentUser = null;

  try {
    currentUser = await requireAuth([
      "cliente",
      "empleado",
      "admin"
    ]);

    if (!currentUser) return;

    applyRoleVisibility(currentUser);

    document.querySelector(".menus-main").style.display = "";
    authStatus.hidden = true;

  } catch (error) {
    authStatus.textContent =
      "No se ha podido verificar la sesión. Recarga la página.";

    return;
  }

  const el = {
    cards: document.querySelector("#menu-cards"),
    status: document.querySelector("#menu-status"),
    limit: document.querySelector("#menu-limit"),
    reload: document.querySelector("#menu-reload"),
    previous: document.querySelector("#menu-previous"),
    next: document.querySelector("#menu-next"),
    page: document.querySelector("#menu-page"),
  };

  let offset = 0;
  let requestNumber = 0;

  const pendingOrders = new Map();

  const euro = new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency: "EUR"
  });

  const components = [
    ["Entrante", "entrante"],
    ["Principal", "principal"],
    ["Postre", "postre"],
    ["Bebida", "bebida"]
  ];

  const setStatus = (message, state = "info") => {
    el.status.textContent = message;
    el.status.dataset.state = state;
  };

  const textOr = (value, fallback) =>
    typeof value === "string" && value.trim()
      ? value
      : fallback;


  // ============================================================
  // 02. NOTIFICACIONES EN TIEMPO REAL
  // ============================================================

  if (currentUser.rol === "cliente") {

    const notification = document.createElement("p");

    notification.className = "menu-status";
    notification.setAttribute("role", "status");
    notification.setAttribute("aria-live", "polite");

    notification.textContent =
      "Conectando notificaciones en tiempo real...";

    el.status.before(notification);

    try {
      const wsClient = new WebSocketClient();

      wsClient.connect(getAccessToken(), {

        onMessage: (message) => {

          switch (message.tipo) {

            case "conexion_exitosa":
              notification.textContent =
                "Notificaciones en tiempo real: conectadas.";
              break;

            case "pedido_confirmado":
              notification.textContent =
                `El personal ha aceptado tu pedido #${message.pedido_id}.`;
              break;

            case "pedido_finalizado":
              notification.textContent =
                `Tu pedido #${message.pedido_id} ha finalizado.`;
              break;
          }
        },

        onClose: () => {
          notification.textContent =
            "Notificaciones en tiempo real: desconectadas.";
        },

        onError: () => {
          notification.textContent =
            "No se pudo establecer la conexión en tiempo real.";
        }
      });

      window.addEventListener("pagehide", () => {
        wsClient.disconnect();
      });

    } catch (error) {
      notification.textContent =
        "Notificaciones en tiempo real no disponibles.";
    }
  }


  // ============================================================
  // 03. BUSINESS API
  // ============================================================

  async function requestBusiness(url, method, body) {

    const response = await fetch(url, {
      method: method,

      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${getAccessToken()}`
      },

      body: JSON.stringify(body)
    });

    if (response.status === 401) {
      clearSession();
      window.location.replace("/web/login.html");

      throw new Error("Sesión expirada.");
    }

    const data = await response.json().catch(() => null);

    if (!response.ok) {

      const detail = data?.detail;

      throw new Error(
        typeof detail === "string"
          ? detail
          : detail
            ? JSON.stringify(detail)
            : `Error HTTP ${response.status}`
      );
    }

    return data;
  }


  // ============================================================
  // 04. ORDER AND PAYMENT CONTROLS
  // ============================================================

  function makeOrderControls(menu) {

    const menuId = Number(menu.menu_id);

    const container = document.createElement("div");

    container.className = "menu-controls";

    const label = document.createElement("label");

    label.textContent = "Cantidad";
    label.htmlFor = `cantidad-${menuId}`;

    const quantity = document.createElement("input");

    quantity.id = `cantidad-${menuId}`;
    quantity.type = "number";
    quantity.min = "1";
    quantity.step = "1";
    quantity.value = "1";

    const orderButton = document.createElement("button");

    orderButton.type = "button";
    orderButton.textContent = "Realizar pedido";

    const payButton = document.createElement("button");

    payButton.type = "button";
    payButton.textContent = "Pagar (simulado)";

    const status = document.createElement("p");

    status.className = "menu-status";
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");

    if (!pendingOrders.has(menuId)) {
      pendingOrders.set(menuId, {
        pedidoId: null,
        cantidad: null,
        busy: false,
        message: ""
      });
    }

    const state = pendingOrders.get(menuId);

    if (state.cantidad !== null) {
      quantity.value = String(state.cantidad);
    }

    function updateControls() {

      const hasOrder = state.pedidoId !== null;

      quantity.disabled = state.busy || hasOrder;

      orderButton.disabled =
        state.busy || hasOrder;

      payButton.disabled =
        state.busy || !hasOrder;

      status.textContent = state.message;
    }


    // Crear pedido real.

    orderButton.addEventListener("click", async () => {

      if (state.busy || state.pedidoId !== null) return;

      const cantidad = Number(quantity.value);

      if (!Number.isSafeInteger(menuId) || menuId <= 0) {
        status.textContent = "Menú no válido.";
        return;
      }

      if (!Number.isSafeInteger(cantidad) || cantidad <= 0) {
        status.textContent = "Cantidad no válida.";
        return;
      }

      state.busy = true;
      state.message = "Creando pedido...";

      updateControls();

      try {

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

        state.pedidoId = pedido.pedido_id;
        state.cantidad = cantidad;

        state.message =
          `Pedido #${pedido.pedido_id} creado. `
          + `Total: ${euro.format(Number(pedido.importe))}`;

      } catch (error) {

        state.message = `Error: ${error.message}`;

      } finally {

        state.busy = false;

        updateControls();
      }
    });


    // Registrar pago simulado de un pedido real.

    payButton.addEventListener("click", async () => {

      if (state.busy || state.pedidoId === null) return;

      state.busy = true;
      state.message = "Registrando pago...";

      updateControls();

      try {

        const pedidoId = state.pedidoId;

        await requestBusiness(
          `/pedidos/${pedidoId}/pago`,
          "POST",
          {
            metodo_pago: "tarjeta"
          }
        );

        state.message =
          `Pedido #${pedidoId} pagado correctamente. `
          + "Esperando al personal.";

        state.pedidoId = null;
        state.cantidad = null;

      } catch (error) {

        state.message = `Error: ${error.message}`;

      } finally {

        state.busy = false;

        updateControls();
      }
    });

    container.append(
      label,
      quantity,
      orderButton,
      payButton,
      status
    );

    updateControls();

    return container;
  }


  // ============================================================
  // 05. MENU COMPONENTS
  // ============================================================

  function makeComponent(label, component) {

    const row = document.createElement("div");

    row.className = "menu-component";

    const term = document.createElement("dt");

    term.textContent = label;

    const description = document.createElement("dd");

    const name = document.createElement("span");

    name.textContent = textOr(
      component?.nombre_plato,
      "Información no disponible"
    );

    const available =
      component?.disponible === 1 ||
      component?.disponible === true;

    const badge = document.createElement("span");

    badge.className =
      "dish-state " +
      (available ? "dish-available" : "dish-unavailable");

    badge.textContent =
      available ? "Disponible" : "No disponible";

    description.append(name, badge);

    row.append(term, description);

    return row;
  }


  // ============================================================
  // 06. MENU CARDS
  // ============================================================

  function makeCard(menu) {

    const card = document.createElement("article");

    card.className = "menu-card";

    const heading = document.createElement("div");

    heading.className = "menu-card-heading";

    const title = document.createElement("h2");

    title.textContent = textOr(
      menu?.nombre_menu,
      "Menú sin nombre"
    );

    const active = document.createElement("span");

    active.className = "menu-state menu-state-active";

    active.textContent = "Activo";

    heading.append(title, active);

    const price = document.createElement("p");

    price.className = "menu-price";

    const value = Number(menu?.menu_precio);

    price.textContent =
      Number.isFinite(value)
        ? euro.format(value)
        : "Precio no disponible";

    const list = document.createElement("dl");

    list.className = "menu-components";

    for (const [label, key] of components) {
      list.append(makeComponent(label, menu?.[key]));
    }

    card.append(heading, price, list);

    // Solo los clientes pueden realizar pedidos y pagos.

    if (currentUser.rol === "cliente") {
      card.append(makeOrderControls(menu));
    }

    return card;
  }


  // ============================================================
  // 07. LOAD MENUS
  // ============================================================

  async function loadMenus() {

    const currentRequest = ++requestNumber;

    const limit = Number(el.limit.value);

    const params = new URLSearchParams({
      limit: String(limit),
      offset: String(offset)
    });

    el.cards.replaceChildren();

    setStatus("Cargando menús...");

    for (const control of [
      el.limit,
      el.reload,
      el.previous,
      el.next
    ]) {
      control.disabled = true;
    }

    try {

      const response = await fetch(
        "/menus?" + params.toString(),
        {
          headers: {
            Accept: "application/json",
            Authorization: `Bearer ${getAccessToken()}`
          }
        }
      );

      if (response.status === 401) {

        clearSession();

        window.location.replace("/web/login.html");

        return;
      }

      if (!response.ok) {
        throw new Error("Respuesta HTTP no válida");
      }

      const payload = await response.json();

      if (
        !Array.isArray(payload?.datos) ||
        !Number.isInteger(payload?.total)
      ) {
        throw new Error("Formato de respuesta no válido");
      }

      if (currentRequest !== requestNumber) return;

      el.page.textContent =
        "Página " + (Math.floor(offset / limit) + 1);

      el.previous.disabled = offset <= 0;

      el.next.disabled =
        offset + payload.datos.length >= payload.total;

      if (payload.datos.length === 0) {

        setStatus(
          "No hay menús activos para mostrar.",
          "empty"
        );

        return;
      }

      for (const menu of payload.datos) {
        el.cards.append(makeCard(menu));
      }

      setStatus(
        "Mostrando " + (offset + 1) + "–" +
        (offset + payload.datos.length) +
        " de " + payload.total + " menús activos."
      );

    } catch (error) {

      if (currentRequest !== requestNumber) return;

      el.cards.replaceChildren();

      el.previous.disabled = true;
      el.next.disabled = true;

      el.page.textContent =
        "Página " + (Math.floor(offset / limit) + 1);

      setStatus(
        "No se pudieron cargar los menús. Inténtalo de nuevo.",
        "error"
      );

      console.error("Error al consultar menús:", error);

    } finally {

      if (currentRequest === requestNumber) {

        el.limit.disabled = false;
        el.reload.disabled = false;
      }
    }
  }


  // ============================================================
  // 08. CATALOG CONTROLS
  // ============================================================

  el.limit.addEventListener("change", () => {
    offset = 0;
    loadMenus();
  });

  el.reload.addEventListener("click", loadMenus);

  el.previous.addEventListener("click", () => {
    offset = Math.max(
      0,
      offset - Number(el.limit.value)
    );

    loadMenus();
  });

  el.next.addEventListener("click", () => {
    offset += Number(el.limit.value);
    loadMenus();
  });

  loadMenus();

})();