
(async () => {
  const authStatus = document.querySelector("#auth-status");

  try {
    const user = await requireAuth();

    if (!user) return;

    applyRoleVisibility(user);

    const roleLabels = {
      cliente: "Área de cliente",
      empleado: "Área de personal",
      admin: "Área de administración",
    };

    const descriptions = {
      cliente: "Descubre los menús disponibles del restaurante.",
      empleado: "Atiende los pedidos y consulta los menús y platos.",
      admin: "Gestiona el restaurante y consulta el cierre de caja.",
    };

    document.querySelector("#home-role").textContent =
      roleLabels[user.rol];

    document.querySelector("#home-description").textContent =
      descriptions[user.rol];

    document.querySelector(".home-main").style.display = "";
    authStatus.hidden = true;

  } catch (error) {
    authStatus.textContent =
      "No se ha podido verificar la sesión. Recarga la página.";

    console.error("Error initializing home page:", error);
  }
})();
