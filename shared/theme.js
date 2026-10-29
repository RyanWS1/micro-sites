(function () {
  var storageKey = "facilit-theme";

  function applyTheme(isDark) {
    if (isDark) {
      document.documentElement.classList.add("theme-dark");
      document.body && document.body.classList.add("theme-dark");
    } else {
      document.documentElement.classList.remove("theme-dark");
      document.body && document.body.classList.remove("theme-dark");
    }
  }

  function markReady() {
    document.documentElement.setAttribute("data-theme-ready", "true");
    if (document.body) {
      document.body.setAttribute("data-theme-ready", "true");
    }
  }

  function syncToggleState() {
    var toggleButton = document.querySelector(".theme-toggle");
    if (!toggleButton) return;
    var isDark = document.body
      ? document.body.classList.contains("theme-dark")
      : document.documentElement.classList.contains("theme-dark");
    toggleButton.setAttribute("aria-pressed", isDark ? "true" : "false");
    toggleButton.setAttribute("title", isDark ? "Ativar tema claro" : "Ativar tema escuro");
  }

  function initToggle() {
    markReady();
    var toggleButton = document.querySelector(".theme-toggle");
    if (!toggleButton) return;

    toggleButton.addEventListener("click", function () {
      var isDark = document.body.classList.toggle("theme-dark");
      document.documentElement.classList.toggle("theme-dark", isDark);
      try {
        localStorage.setItem(storageKey, isDark ? "dark" : "light");
      } catch (e) {}
      syncToggleState();
    });

    syncToggleState();
  }

  markReady();

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initToggle);
  } else {
    initToggle();
  }
})();
