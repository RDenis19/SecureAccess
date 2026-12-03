(() => {
  const controls = [];

  for (const button of document.querySelectorAll(".user-password-toggle")) {
    const input = document.getElementById(button.getAttribute("aria-controls"));
    if (!(input instanceof HTMLInputElement) || input.type !== "password" || input.form !== button.form) continue;

    function setVisible(visible) {
      input.type = visible ? "text" : "password";
      const action = visible ? "Ocultar" : "Mostrar";
      button.textContent = action;
      button.setAttribute("aria-label", `${action} ${button.dataset.passwordLabel}`);
    }

    button.addEventListener("click", () => setVisible(input.type === "password"));
    controls.push(setVisible);
    button.hidden = false;
  }

  window.addEventListener("pagehide", () => {
    for (const setVisible of controls) setVisible(false);
  });
})();
