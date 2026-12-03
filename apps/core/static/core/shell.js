(() => {
  const shell = document.querySelector(".sa-shell");
  if (!shell) return;

  const toggle = shell.querySelector(".sa-toggle");
  const label = toggle.querySelector(".sa-sr");
  const sidebar = shell.querySelector("#sa-navigation");
  const profile = shell.querySelector(".sa-profile");
  const mobile = window.matchMedia("(max-width: 48rem)");
  const key = "secureaccess.sidebar.compact";
  let compact = false;
  let open = false;

  try {
    compact = localStorage.getItem(key) === "1";
  } catch {
    // Navigation remains available if browser storage is blocked.
  }

  function update() {
    const expanded = mobile.matches ? open : !compact;
    shell.classList.toggle("sa-compact", !mobile.matches && compact);
    sidebar.hidden = mobile.matches && !open;
    toggle.setAttribute("aria-expanded", String(expanded));
    label.textContent = expanded
      ? (mobile.matches ? "Cerrar navegación" : "Contraer navegación")
      : (mobile.matches ? "Abrir navegación" : "Expandir navegación");
  }

  toggle.addEventListener("click", () => {
    if (mobile.matches) {
      open = !open;
    } else {
      compact = !compact;
      try {
        localStorage.setItem(key, compact ? "1" : "0");
      } catch {
        // Only the visual preference is optional.
      }
    }
    update();
    if (mobile.matches && open) sidebar.querySelector("nav a").focus();
  });

  mobile.addEventListener("change", () => {
    const insideSidebar = sidebar.contains(document.activeElement);
    open = false;
    update();
    if (mobile.matches && insideSidebar) toggle.focus();
  });

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    if (profile.open) {
      profile.open = false;
      profile.querySelector("summary").focus();
    } else if (mobile.matches && open) {
      open = false;
      update();
      toggle.focus();
    }
  });

  document.addEventListener("click", (event) => {
    if (profile.open && !profile.contains(event.target)) profile.open = false;
  });

  update();
  toggle.hidden = false;
})();
