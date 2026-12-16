
(async () => {
  // Validate session and staff permissions.
  const authStatus = document.querySelector("#auth-status");

  try {
    const user = await requireAuth(["empleado", "admin"]);
    if (!user) return;

    applyRoleVisibility(user);

    document.querySelector(".platos-main").style.display = "";
    authStatus.hidden = true;
  } catch (error) {
    authStatus.textContent =
      "No se ha podido verificar la sesión. Recarga la página.";
    return;
  }

  const el = {
    tipo: document.querySelector("#tipo"),
    disponible: document.querySelector("#disponible"),
    limit: document.querySelector("#limit"),
    consultar: document.querySelector("#btn-consultar"),
    previous: document.querySelector("#btn-anterior"),
    next: document.querySelector("#btn-siguiente"),
    table: document.querySelector("#tabla-platos"),
    status: document.querySelector("#mensaje"),
    total: document.querySelector("#total"),
    page: document.querySelector("#pagina"),
  };

  let tipoActual = "";
  let disponibleActual = "";
  let limit = 10;
  let offset = 0;
  let total = 0;
  let loading = false;

  const euro = new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency: "EUR",
  });

  // Search filters and request parameters.

  function readFilters() {
    tipoActual = el.tipo.value;
    disponibleActual = el.disponible.value;
    limit = Number(el.limit.value);
    offset = 0;
  }

  function buildURL() {
    const params = new URLSearchParams({
      limit: String(limit),
      offset: String(offset),
    });

    if (tipoActual !== "") params.set("tipo", tipoActual);
    if (disponibleActual !== "") {
      params.set("disponible", disponibleActual);
    }

    return "/platos?" + params.toString();
  }

  const setStatus = (message, state = "") => {
    el.status.textContent = message;
    el.status.className = state;
  };

  // Table rendering.

  function makeCell(row, value, className = "") {
    const cell = document.createElement("td");
    cell.textContent = value;

    if (className) cell.className = className;

    row.append(cell);
  }

  function renderDishes(dishes) {
    el.table.replaceChildren();

    for (const dish of dishes) {
      const row = document.createElement("tr");

      makeCell(row, dish.plato_id);
      makeCell(row, dish.nombre_plato);
      makeCell(row, dish.tipo);
      makeCell(row, euro.format(Number(dish.precio)));

      const available = Number(dish.disponible) === 1;

      makeCell(
        row,
        available ? "Sí" : "No",
        available ? "disponible" : "no-disponible"
      );

      el.table.append(row);
    }
  }

  // Pagination and interface state.

  function updatePagination() {
    el.total.textContent = `Total: ${total} platos`;

    const currentPage =
      total === 0 ? 0 : Math.floor(offset / limit) + 1;

    const totalPages = Math.ceil(total / limit);

    el.page.textContent =
      `Página ${currentPage} de ${totalPages}`;

    el.previous.disabled = loading || offset === 0;
    el.next.disabled = loading || offset + limit >= total;
  }

  function setLoading(state) {
    loading = state;

    for (const control of [
      el.consultar,
      el.tipo,
      el.disponible,
      el.limit,
    ]) {
      control.disabled = state;
    }

    updatePagination();
  }

  // API communication.

  async function loadDishes() {
    if (loading) return;

    setLoading(true);
    setStatus("Cargando platos…");

    try {
      const response = await fetch(buildURL(), {
        headers: {
          Accept: "application/json",
          Authorization: `Bearer ${getAccessToken()}`,
        },
      });

      if (response.status === 401) {
        clearSession();
        window.location.replace("/web/login.html");
        return;
      }

      if (response.status === 403) {
        setStatus("No tienes permiso para consultar los platos.", "error");
        el.table.replaceChildren();
        total = 0;
        offset = 0;
        return;
      }

      const payload = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof payload.detail === "string"
            ? payload.detail
            : `Error HTTP ${response.status}`
        );
      }

      if (
        !Array.isArray(payload?.datos) ||
        !Number.isInteger(payload?.total)
      ) {
        throw new Error("Formato de respuesta no válido");
      }

      total = payload.total;
      renderDishes(payload.datos);

      if (payload.datos.length === 0) {
        setStatus("No se encontraron platos.");
      } else {
        setStatus("Consulta realizada correctamente.", "exito");
      }
    } catch (error) {
      console.error("Error al consultar platos:", error);

      setStatus(`Error: ${error.message}`, "error");

      el.table.replaceChildren();
      total = 0;
      offset = 0;
    } finally {
      setLoading(false);
    }
  }

  // Event listeners.

  el.consultar.addEventListener("click", () => {
    readFilters();
    loadDishes();
  });

  el.previous.addEventListener("click", () => {
    if (!loading && offset > 0) {
      offset = Math.max(0, offset - limit);
      loadDishes();
    }
  });

  el.next.addEventListener("click", () => {
    if (!loading && offset + limit < total) {
      offset += limit;
      loadDishes();
    }
  });

  // Initial page load.

  readFilters();
  loadDishes();
})();
