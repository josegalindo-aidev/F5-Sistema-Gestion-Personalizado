(async () => {

  // Validate the session before initializing the menu catalog.

  const authStatus = document.querySelector("#auth-status");

  try {

    const user = await requireAuth([
      "cliente",
      "empleado",
      "admin"
    ]);

    if (!user) return;

    applyRoleVisibility(user);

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
  const euro = new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" });
  const components = [["Entrante", "entrante"], ["Principal", "principal"], ["Postre", "postre"], ["Bebida", "bebida"]];
  const setStatus = (message, state = "info") => {
    el.status.textContent = message;
    el.status.dataset.state = state;
  };
  const textOr = (value, fallback) =>
    typeof value === "string" && value.trim() ? value : fallback;

  function makeComponent(label, component) {
    const row = document.createElement("div");
    row.className = "menu-component";
    const term = document.createElement("dt");
    term.textContent = label;
    const description = document.createElement("dd");
    const name = document.createElement("span");
    name.textContent = textOr(component?.nombre_plato, "Información no disponible");
    const available = component?.disponible === 1 || component?.disponible === true;
    const badge = document.createElement("span");
    badge.className = "dish-state " + (available ? "dish-available" : "dish-unavailable");
    badge.textContent = available ? "Disponible" : "No disponible";
    description.append(name, badge);
    row.append(term, description);
    return row;
  }

  function makeCard(menu) {
    const card = document.createElement("article");
    card.className = "menu-card";
    const heading = document.createElement("div");
    heading.className = "menu-card-heading";
    const title = document.createElement("h2");
    title.textContent = textOr(menu?.nombre_menu, "Menú sin nombre");
    const active = document.createElement("span");
    active.className = "menu-state menu-state-active";
    active.textContent = "Activo";
    heading.append(title, active);
    const price = document.createElement("p");
    price.className = "menu-price";
    const value = Number(menu?.menu_precio);
    price.textContent = Number.isFinite(value) ? euro.format(value) : "Precio no disponible";
    const list = document.createElement("dl");
    list.className = "menu-components";
    for (const [label, key] of components) list.append(makeComponent(label, menu?.[key]));
    card.append(heading, price, list);
    return card;
  }

  async function loadMenus() {
    const currentRequest = ++requestNumber;
    const limit = Number(el.limit.value);
    const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    el.cards.replaceChildren();
    setStatus("Cargando menús…");
    for (const control of [el.limit, el.reload, el.previous, el.next]) control.disabled = true;
    try {
      const response = await fetch("/menus?" + params.toString(), {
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
      if (!response.ok) throw new Error("Respuesta HTTP no válida");
      const payload = await response.json();
      if (!Array.isArray(payload?.datos) || !Number.isInteger(payload?.total)) {
        throw new Error("Formato de respuesta no válido");
      }
      if (currentRequest !== requestNumber) return;
      el.page.textContent = "Página " + (Math.floor(offset / limit) + 1);
      el.previous.disabled = offset <= 0;
      el.next.disabled = offset + payload.datos.length >= payload.total;
      if (payload.datos.length === 0) {
        setStatus("No hay menús activos para mostrar.", "empty");
        return;
      }
      for (const menu of payload.datos) el.cards.append(makeCard(menu));
      setStatus("Mostrando " + (offset + 1) + "–" +
        (offset + payload.datos.length) + " de " + payload.total + " menús activos.");
    } catch (error) {
      if (currentRequest !== requestNumber) return;
      el.cards.replaceChildren();
      el.previous.disabled = true;
      el.next.disabled = true;
      el.page.textContent = "Página " + (Math.floor(offset / limit) + 1);
      setStatus("No se pudieron cargar los menús. Inténtalo de nuevo.", "error");
      console.error("Error al consultar menús:", error);
    } finally {
      if (currentRequest === requestNumber) el.limit.disabled = false;
      if (currentRequest === requestNumber && !el.previous.disabled && !el.next.disabled) {
        el.reload.disabled = false;
      } else if (currentRequest === requestNumber) {
        el.reload.disabled = false;
      }
    }
  }
  el.limit.addEventListener("change", () => { offset = 0; loadMenus(); });
  el.reload.addEventListener("click", loadMenus);
  el.previous.addEventListener("click", () => {
    offset = Math.max(0, offset - Number(el.limit.value));
    loadMenus();
  });
  el.next.addEventListener("click", () => { offset += Number(el.limit.value); loadMenus(); });
  loadMenus();
})();
