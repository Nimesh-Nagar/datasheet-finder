// Theme: "light", "dark" or "system" (follow the operating system).
// Loaded in <head> WITHOUT defer, so the right colours apply before the first paint (no white flash).

(function () {
  const STORAGE_KEY = "theme";
  const systemDark = window.matchMedia("(prefers-color-scheme: dark)");

  function savedChoice() {
    try {
      return localStorage.getItem(STORAGE_KEY) || "system";
    } catch {
      return "system"; // storage blocked (e.g. private mode): fall back quietly
    }
  }

  function apply(choice) {
    const dark =
      choice === "dark" || (choice === "system" && systemDark.matches);
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    document
      .querySelectorAll(".theme-switch button")
      .forEach((btn) =>
        btn.setAttribute(
          "aria-pressed",
          String(btn.dataset.themeChoice === choice),
        ),
      );
  }

  function choose(choice) {
    try {
      localStorage.setItem(STORAGE_KEY, choice);
    } catch {
      /* not saved, but still applied for this visit */
    }
    apply(choice);
  }

  // 1. Before paint: set the colours.
  apply(savedChoice());

  // 2. When the OS switches light/dark and the user picked "system", follow it live.
  systemDark.addEventListener("change", () => {
    if (savedChoice() === "system") apply("system");
  });

  // 3. Once the page exists: wire up the buttons and mark the current one.
  document.addEventListener("DOMContentLoaded", () => {
    document
      .querySelectorAll(".theme-switch button")
      .forEach((btn) =>
        btn.addEventListener("click", () => choose(btn.dataset.themeChoice)),
      );
    apply(savedChoice());
  });
})();
