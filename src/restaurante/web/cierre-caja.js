(async () => {
  const authStatus = document.querySelector("#auth-status");

  try {
    const user = await requireAuth(["admin"]);

    if (!user) return;

    applyRoleVisibility(user);

    document.querySelector(".home-main").style.display = "";
    authStatus.hidden = true;

    // TODO: Initialize cash closing functionality.

  } catch (error) {
    authStatus.textContent =
      "No se ha podido verificar la sesión. Recarga la página.";
  }
})();