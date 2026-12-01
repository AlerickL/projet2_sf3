// A click on the chain link of a heading or a signature copies the address of that section,
// and says so in a short message, instead of only changing the address of the page.
(() => {
  const TITLE = "Copier le lien vers cette section";
  const COPIED = "Lien copié";
  const FAILED = "Copie impossible : le lien est dans la barre d'adresse";

  // The classic copy works at once inside a click, even in a page opened from a file. The
  // Clipboard API comes second: it may wait on a permission that never comes, hence the time limit.
  function copyWithSelection(text) {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    let done = false;
    try {
      done = document.execCommand("copy");
    } catch {
      done = false;
    }
    area.remove();
    return done;
  }

  async function copy(text) {
    if (copyWithSelection(text)) {
      return;
    }
    if (!navigator.clipboard) {
      throw new Error("no clipboard");
    }
    const timeout = new Promise((_, reject) => setTimeout(() => reject(new Error("timeout")), 1500));
    await Promise.race([navigator.clipboard.writeText(text), timeout]);
  }

  function notify(message) {
    const toast = document.createElement("div");
    toast.className = "qt-permalink-toast";
    toast.setAttribute("role", "status");
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.classList.add("qt-permalink-toast-hidden"), 1400);
    setTimeout(() => toast.remove(), 1800);
  }

  document.addEventListener("DOMContentLoaded", () => {
    for (const link of document.querySelectorAll("a.headerlink")) {
      link.title = TITLE;
      link.setAttribute("aria-label", TITLE);
      link.addEventListener("click", async (event) => {
        event.preventDefault();
        const address = new URL(link.getAttribute("href"), window.location.href).href;
        history.replaceState(null, "", address);
        try {
          await copy(address);
          notify(COPIED);
        } catch {
          notify(FAILED);
        }
      });
    }
  });
})();
