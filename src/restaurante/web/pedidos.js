// ============================================================
// GESTIÓN DE PEDIDOS - PERSONAL DEL RESTAURANTE
// ============================================================
//
// Usa la sesión iniciada en la aplicación (auth.js).
// Las reglas de negocio se comprueban en el Backend.
//
// ============================================================

(async () => {

  const authStatus = document.querySelector("#auth-status");
  let user;

  try {
    user = await requireAuth(["empleado", "admin"]);

    if (!user) return;

    applyRoleVisibility(user);

    document.querySelector(".menus-main").style.display = "";
    authStatus.hidden = true;

  } catch (error) {
    authStatus.textContent =
      "No se ha podido verificar la sesión. Recarga la página.";
    return;
  }

  const status = document.querySelector("#pedidos-status");
  const realtimeStatus = document.querySelector("#realtime-status");

  const euro = new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency: "EUR"
  });

  const setStatus = (message, state = "info") => {
    status.textContent = message;
    status.dataset.state = state;
  };

  async function request(url, method = "GET", body) {
    const headers = { "Authorization": `Bearer ${getAccessToken()}` };

    if (body) headers["Content-Type"] = "application/json";

    const response = await fetch(url, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined
    });

    if (response.status === 401) {
      logout();
      throw new Error("La sesión ha caducado.");
    }

    const data = await response.json().catch(() => null);

    if (!response.ok) {
      throw new Error(
        typeof data?.detail === "string"
          ? data.detail
          : "No se ha podido completar la operación."
      );
    }

    return data;
  }


  // ============================================================
  // LISTAS DE PEDIDOS
  // ============================================================

  const lists = [
    {
      body: document.querySelector("#disponibles-body"),
      summary: document.querySelector("#disponibles-summary"),
      query: "sin_asignar=true&estado=confirmado",
      empty: "No hay pedidos pendientes de atender.",
      action: "Reclamar",
      done: "reclamado",
      send: (id) => request(`/pedidos/${id}/asignacion`, "PATCH")
    },
    {
      body: document.querySelector("#propios-body"),
      summary: document.querySelector("#propios-summary"),
      query: `empleado_id=${user.empleado_id}&estado=confirmado`,
      empty: "No tienes pedidos en curso.",
      action: "Finalizar",
      done: "finalizado",
      send: (id) =>
        request(`/pedidos/${id}/estado`, "PATCH", { estado: "finalizado" })
    }
  ];

  function createRow(list, pedido) {
    const row = document.createElement("tr");

    const values = [
      `#${pedido.pedido_id}`,
      new Date(pedido.fecha).toLocaleString("es-ES", {
        dateStyle: "short",
        timeStyle: "short"
      }),
      euro.format(pedido.importe)
    ];

    for (const value of values) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }

    const button = document.createElement("button");
    button.type = "button";
    button.textContent = list.action;
    button.setAttribute(
      "aria-label",
      `${list.action} pedido #${pedido.pedido_id}`
    );

    button.addEventListener("click", async () => {
      button.disabled = true;

      try {
        await list.send(pedido.pedido_id);
        setStatus(`Pedido #${pedido.pedido_id} ${list.done}.`);
      } catch (error) {
        setStatus(error.message, "error");
      }

      // También tras un error: otra persona puede haberlo reclamado antes.
      await loadOrders();
    });

    const cell = document.createElement("td");
    cell.append(button);
    row.append(cell);

    return row;
  }

  let requestNumber = 0;

  async function loadOrders() {
    const current = ++requestNumber;

    try {
      const results = await Promise.all(
        lists.map((list) => request(`/pedidos?${list.query}&limit=100`))
      );

      // Se descarta una respuesta que llega después de otra más reciente.
      if (current !== requestNumber) return;

      results.forEach(({ datos, total }, index) => {
        const list = lists[index];

        // La API devuelve primero los recientes; se atienden los antiguos.
        list.body.replaceChildren(
          ...[...datos].reverse().map((pedido) => createRow(list, pedido))
        );

        if (total === 0) {
          list.summary.textContent = list.empty;
        } else if (total > datos.length) {
          list.summary.textContent =
            `Se muestran ${datos.length} de ${total} pedidos.`;
        } else {
          list.summary.textContent = `Pedidos: ${total}`;
        }
      });

    } catch (error) {
      setStatus(error.message, "error");
    }
  }


  // ============================================================
  // NOTIFICACIONES EN TIEMPO REAL
  // ============================================================

  const wsClient = new WebSocketClient();

  wsClient.connect(getAccessToken(), {
    onMessage: (message) => {
      if (message.tipo === "conexion_exitosa") {
        realtimeStatus.textContent =
          "Notificaciones en tiempo real: conectadas.";

        // Recupera los pagos recibidos mientras se conectaba.
        loadOrders();

      } else if (message.tipo === "pedido_pagado") {
        setStatus(`Nuevo pedido pagado: #${message.pedido_id}.`);
        loadOrders();
      }
    },

    onClose: () => {
      realtimeStatus.textContent =
        "Notificaciones en tiempo real: desconectadas. Usa «Actualizar».";
    }
  });

  window.addEventListener("pagehide", () => wsClient.disconnect());

  document
    .querySelector("#pedidos-reload")
    .addEventListener("click", () => loadOrders());

  await loadOrders();

})();
