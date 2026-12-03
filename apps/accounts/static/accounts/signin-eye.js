(() => {
  const form = document.querySelector(".sa-signin-card form");
  const button = form?.querySelector("[data-signin-eye]");
  const field = button && document.getElementById(button.getAttribute("aria-controls"));
  if (!(field instanceof HTMLInputElement) || field.form !== form || field.type !== "password") return;

  function setVisible(visible) {
    field.type = visible ? "text" : "password";
    button.dataset.visible = String(visible);
    button.setAttribute("aria-label", visible ? "Ocultar la contraseña" : "Mostrar la contraseña");
  }

  const username = form.elements.namedItem("username");
  if (username instanceof HTMLInputElement) username.placeholder = "Ingresa tu usuario";
  field.placeholder = "Ingresa tu contraseña";
  button.addEventListener("click", () => setVisible(field.type === "password"));
  button.hidden = false;

  const submit = form.querySelector("[type=submit]");
  form.addEventListener("submit", (event) => {
    if (submit.disabled) {
      event.preventDefault();
      return;
    }
    submit.disabled = true;
    submit.setAttribute("aria-busy", "true");
  });
  window.addEventListener("pagehide", () => setVisible(false));
  window.addEventListener("pageshow", () => {
    submit.disabled = false;
    submit.removeAttribute("aria-busy");
  });
})();
