// Menu se jménem v hlavičce: zavření kliknutím mimo a klávesou Escape.
(() => {
  const menu = document.querySelector("details.uzivatel");
  if (!menu) return;

  document.addEventListener("click", (e) => {
    if (menu.open && !menu.contains(e.target)) menu.open = false;
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && menu.open) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
})();
