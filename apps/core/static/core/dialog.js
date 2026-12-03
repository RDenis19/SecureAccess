(() => {
  if (typeof HTMLDialogElement === "undefined" || !HTMLDialogElement.prototype.showModal) return;

  const openers = new WeakMap();
  for (const dialog of document.querySelectorAll("dialog.sa-dialog")) {
    dialog.addEventListener("click", (event) => {
      if (event.target.closest("[data-close-dialog]")) dialog.close();
    });
    dialog.addEventListener("close", () => {
      dialog.querySelectorAll("form").forEach((form) => form.reset());
      dialog.querySelectorAll('[data-password-visible="true"]').forEach((button) => button.click());
      openers.get(dialog)?.focus();
    });
  }

  for (const trigger of document.querySelectorAll("[data-open-dialog]")) {
    trigger.addEventListener("click", (event) => {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
          event.shiftKey || event.altKey) return;
      const dialog = document.getElementById(trigger.dataset.openDialog);
      if (!(dialog instanceof HTMLDialogElement) || dialog.open) return;
      dialog.showModal();
      openers.set(dialog, trigger);
      event.preventDefault();
    });
  }
})();
