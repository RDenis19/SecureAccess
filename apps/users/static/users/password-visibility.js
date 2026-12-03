(() => {
  const controls = [];

  for (const button of document.querySelectorAll(".user-password-toggle")) {
    const input = document.getElementById(button.getAttribute("aria-controls"));
    if (!(input instanceof HTMLInputElement) || input.type !== "password" || input.form !== button.form) continue;

    const caption = button.querySelector("[data-password-toggle-text]") ?? button;

    function setVisible(visible) {
      input.type = visible ? "text" : "password";
      const action = visible ? "Ocultar" : "Mostrar";
      caption.textContent = action;
      button.dataset.passwordVisible = String(visible);
      if (button.hasAttribute("title")) button.title = action + " " + button.dataset.passwordLabel;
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
