(async () => {

  // ============================================================
  // 01. AUTENTICACIÓN Y AUTORIZACIÓN
  // ============================================================

  const authStatus = document.querySelector("#auth-status");

  try {

    const user = await requireAuth(["admin"]);

    if (!user) return;

    applyRoleVisibility(user);

    document.querySelector(".home-main").style.display = "";

    authStatus.hidden = true;

  } catch (error) {

    authStatus.textContent =
      "No se ha podido verificar la sesión. Recarga la página.";

    return;
  }


  // ============================================================
  // 02. ELEMENTOS DE LA INTERFAZ
  // ============================================================

  const form = document.getElementById("caja-form");

  const fechaInput = document.getElementById("caja-fecha");

  const consultarButton = document.getElementById("consultar-caja");

  const cajaStatus = document.getElementById("caja-status");

  const exportStatus = document.getElementById("export-status");

  const totalIngresos = document.getElementById("total-ingresos");

  const totalTarjeta = document.getElementById("total-tarjeta");

  const totalEfectivo = document.getElementById("total-efectivo");

  const totalPagos = document.getElementById("total-pagos");

  const exportButtons = document.querySelectorAll("[data-export]");

  const euro = new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency: "EUR"
  });


  // ============================================================
  // 03. FECHA LOCAL
  // ============================================================

  function fechaActual() {

    const now = new Date();

    const year = now.getFullYear();

    const month = String(now.getMonth() + 1).padStart(2, "0");

    const day = String(now.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;
  }

  fechaInput.value = fechaActual();


  // ============================================================
  // 04. PETICIONES AUTENTICADAS
  // ============================================================

  async function authenticatedFetch(url) {

    const response = await fetch(url, {

      headers: {
        Authorization: `Bearer ${getAccessToken()}`
      },

      cache: "no-store"
    });

    if (response.status === 401) {

      clearSession();

      window.location.replace("/web/login.html");

      throw new Error("Sesión expirada.");
    }

    if (!response.ok) {

      const data = await response.json().catch(() => null);

      const detail = data?.detail;

      throw new Error(
        typeof detail === "string"
          ? detail
          : `Error HTTP ${response.status}`
      );
    }

    return response;
  }


  // ============================================================
  // 05. VALIDACIÓN Y FORMATO DE IMPORTES
  // ============================================================

  function parseNumber(value) {

    if (
      value === null ||
      value === undefined ||
      value === ""
    ) {
      throw new Error("Datos de caja incompletos.");
    }

    const number = Number(value);

    if (!Number.isFinite(number)) {

      throw new Error("Importe no válido.");
    }

    return number;
  }


  function clearSummary() {

    totalIngresos.textContent = "—";

    totalTarjeta.textContent = "—";

    totalEfectivo.textContent = "—";

    totalPagos.textContent = "—";
  }


  // ============================================================
  // 06. CONSULTAR CIERRE DE CAJA
  // ============================================================

  async function consultarCaja() {

    const fecha = fechaInput.value;

    if (!fecha) return;

    consultarButton.disabled = true;

    fechaInput.disabled = true;

    cajaStatus.textContent = "Consultando cierre de caja...";

    cajaStatus.dataset.state = "info";

    clearSummary();

    try {

      const params = new URLSearchParams({
        fecha: fecha
      });

      const response = await authenticatedFetch(
        "/caja/cierre?" + params.toString()
      );

      const data = await response.json();

      const ingresos = parseNumber(data.total_ingresos);

      const tarjeta = parseNumber(data.total_tarjeta);

      const efectivo = parseNumber(data.total_efectivo);

      const pagos = parseNumber(data.total_pagos);


      // Mostrar los resultados proporcionados por el backend.

      totalIngresos.textContent = euro.format(ingresos);

      totalTarjeta.textContent = euro.format(tarjeta);

      totalEfectivo.textContent = euro.format(efectivo);

      totalPagos.textContent = String(pagos);

      cajaStatus.textContent =
        `Resumen de ingresos del ${fecha}.`;

      cajaStatus.dataset.state = "success";

    } catch (error) {

      cajaStatus.textContent =
        `Error al consultar la caja: ${error.message}`;

      cajaStatus.dataset.state = "error";

    } finally {

      consultarButton.disabled = false;

      fechaInput.disabled = false;
    }
  }


  form.addEventListener("submit", async (event) => {

    event.preventDefault();

    await consultarCaja();
  });


  // ============================================================
  // 07. EXPORTAR ARCHIVOS CSV
  // ============================================================

  async function exportarCSV(recurso, button) {

    const allowedResources = [
      "pedidos",
      "pagos",
      "caja"
    ];

    if (!allowedResources.includes(recurso)) return;

    button.disabled = true;

    exportStatus.textContent =
      `Preparando exportación de ${recurso}...`;

    exportStatus.dataset.state = "info";

    try {

      const response = await authenticatedFetch(
        `/exportaciones/${recurso}`
      );

      const blob = await response.blob();

      const url = URL.createObjectURL(blob);

      const link = document.createElement("a");

      link.href = url;

      link.download = `${recurso}.csv`;

      document.body.appendChild(link);

      link.click();

      link.remove();

      setTimeout(() => {
        URL.revokeObjectURL(url);
      }, 1000);

      exportStatus.textContent =
        `Archivo ${recurso}.csv generado correctamente.`;

      exportStatus.dataset.state = "success";

    } catch (error) {

      exportStatus.textContent =
        `Error al exportar: ${error.message}`;

      exportStatus.dataset.state = "error";

    } finally {

      button.disabled = false;
    }
  }


  exportButtons.forEach((button) => {

    button.addEventListener("click", async () => {

      await exportarCSV(
        button.dataset.export,
        button
      );
    });
  });


  // ============================================================
  // 08. INITIALIZATION
  // ============================================================

  await consultarCaja();

})();