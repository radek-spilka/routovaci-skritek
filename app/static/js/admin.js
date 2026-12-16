// Administrace: filtry se odešlou hned po změně, smazání se nejdřív potvrdí.
(() => {
  document.querySelectorAll("form[data-auto-odeslat]").forEach((formular) => {
    formular.querySelector("[data-bez-js]")?.setAttribute("hidden", "");
    formular.addEventListener("change", (e) => {
      if (e.target.matches("select, input[type=checkbox]")) formular.requestSubmit();
    });
  });

  document.addEventListener("submit", (e) => {
    const otazka = e.target.dataset.potvrdit;
    if (otazka && !confirm(otazka)) e.preventDefault();
  });
})();
