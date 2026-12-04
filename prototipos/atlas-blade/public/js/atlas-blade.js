/* Interacción accesible mínima de navegación (menú móvil y desplegable "Más").
   No simula autenticación, consultas a API ni almacenamiento de datos. */
(function () {
  "use strict";

  var menuToggle = document.querySelector("[data-menu-toggle]");
  var nav = document.getElementById("primary-navigation");
  var moreWrapper = document.querySelector("[data-more-menu]");
  var moreTrigger = document.querySelector("[data-more-trigger]");

  function setMoreOpen(open) {
    if (!moreWrapper || !moreTrigger) return;
    moreWrapper.classList.toggle("is-open", open);
    moreTrigger.setAttribute("aria-expanded", open ? "true" : "false");
  }

  function setMenuOpen(open) {
    if (!menuToggle || !nav) return;
    nav.classList.toggle("navigation-open", open);
    menuToggle.setAttribute("aria-expanded", open ? "true" : "false");
    menuToggle.setAttribute("aria-label", open ? "Cerrar menú" : "Abrir menú");
    if (!open) setMoreOpen(false);
  }

  if (menuToggle && nav) {
    menuToggle.addEventListener("click", function () {
      var expanded = menuToggle.getAttribute("aria-expanded") === "true";
      setMenuOpen(!expanded);
    });

    nav.addEventListener("click", function (event) {
      if (event.target.closest("a[href]")) {
        setMenuOpen(false);
      }
    });
  }

  if (moreWrapper && moreTrigger) {
    moreTrigger.addEventListener("click", function () {
      var expanded = moreTrigger.getAttribute("aria-expanded") === "true";
      setMoreOpen(!expanded);
    });

    document.addEventListener("pointerdown", function (event) {
      if (!moreWrapper.contains(event.target)) {
        setMoreOpen(false);
      }
    });
  }

  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    if (moreWrapper && moreWrapper.classList.contains("is-open")) {
      setMoreOpen(false);
      if (moreTrigger) moreTrigger.focus();
      return;
    }
    if (nav && nav.classList.contains("navigation-open")) {
      setMenuOpen(false);
      if (menuToggle) menuToggle.focus();
    }
  });
})();
