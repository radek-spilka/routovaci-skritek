// Filtr katalogu bez načtení stránky: fetch na GET /api/produkty a překreslení výpisu.
(() => {
  const formular = document.getElementById("filtr");
  const vypis = document.getElementById("vypis");
  const vzor = document.getElementById("vzor-karty");
  const nadpisPoctu = document.getElementById("pocet-vysledku");
  const nicNenalezeno = document.getElementById("nic-nenalezeno");
  const chyba = document.getElementById("chyba-filtru");
  const stitky = document.getElementById("stitky");
  const nadpis = document.getElementById("nadpis-katalogu");
  const drobekKategorie = document.getElementById("drobek-kategorie");
  const panel = document.getElementById("panel-filtru");
  const tlacitkoOtevrit = document.querySelector("[data-otevrit-filtry]");
  const razeni = document.querySelector('select[name="razeni"]');
  const sekceVysledku = vypis.closest("section");
  const klidnyPohyb = matchMedia("(prefers-reduced-motion: reduce)");

  document.querySelectorAll("[data-bez-js]").forEach((el) => (el.hidden = true));

  const pocetProduktu = (n) => (n === 1 ? "1 produkt" : n >= 2 && n <= 4 ? `${n} produkty` : `${n} produktů`);
  const textPopisku = (input) => input.closest("label")?.textContent.trim() ?? input.value;
  const formatCislo = (v) => Number(v).toLocaleString("cs-CZ");

  function parametry() {
    const p = new URLSearchParams();
    for (const [nazev, hodnota] of new FormData(formular)) {
      if (hodnota === "") continue;
      if (nazev === "poe" && hodnota === "zadne") continue;
      if (nazev === "razeni" && hodnota === "cena_asc") continue;
      p.append(nazev, hodnota);
    }
    return p;
  }

  function vykresliKartu(produkt) {
    const karta = vzor.content.firstElementChild.cloneNode(true);   // kopie vzoru <template>
    const pole = (nazev) => karta.querySelector(`[data-pole="${nazev}"]`);
    pole("url").href = produkt.url;
    pole("obrazek").src = produkt.obrazek;
    pole("nazev").href = produkt.url;
    pole("nazev").textContent = produkt.nazev;    // textContent = text, ne HTML (ochrana proti XSS)
    for (const radek of produkt.parametry) {
      const li = document.createElement("li");
      li.textContent = radek;
      pole("parametry").append(li);
    }
    pole("cena_text").textContent = produkt.cena_text;
    pole("dostupnost").textContent = produkt.dostupnost;
    pole("dostupnost").toggleAttribute("data-neni-skladem", produkt.skladem_ks === 0);
    const doKosiku = karta.querySelector("[data-do-kosiku]");
    if (doKosiku) {
      doKosiku.dataset.doKosiku = produkt.id;
      doKosiku.disabled = produkt.skladem_ks === 0;
    }
    return karta;
  }

  function vykresli(data) {
    sekceVysledku.style.minHeight = `${sekceVysledku.offsetHeight}px`;
    vypis.replaceChildren(...data.produkty.map(vykresliKartu));
    nadpisPoctu.textContent = `Nalezeno ${pocetProduktu(data.pocet)}`;
    nicNenalezeno.hidden = data.pocet > 0;
    document.querySelectorAll("[data-pocet-tlacitko]").forEach(
      (b) => (b.textContent = `Zobrazit ${pocetProduktu(data.pocet)}`));
    if (!panel.hasAttribute("data-otevreny")) posunNaVysledky();
    else sekceVysledku.style.minHeight = "";
  }

  function posunNaVysledky() {
    const uvolnit = () => (sekceVysledku.style.minHeight = "");
    const vyskaHlavicky = document.querySelector("body > header").offsetHeight;
    if (sekceVysledku.getBoundingClientRect().top >= vyskaHlavicky) return uvolnit();
    const plynule = !klidnyPohyb.matches;
    sekceVysledku.scrollIntoView({ behavior: plynule ? "smooth" : "auto", block: "start" });
    if (!plynule) return uvolnit();
    addEventListener("scrollend", uvolnit, { once: true });
    setTimeout(uvolnit, 800);
  }

  function aktualizujNadpis() {
    const vybrane = [...formular.querySelectorAll('input[name="kategorie"]:checked')];
    const nazev = vybrane.length === 1 ? textPopisku(vybrane[0]) : null;
    nadpis.textContent = nazev ?? "Katalog";
    drobekKategorie.hidden = !nazev;
    drobekKategorie.firstElementChild.textContent = nazev ?? "";
    document.title = `${nazev ?? "Katalog"} – Routovací Skřítek`;
  }

  const POPISY = {
    cena_od: (v) => `Cena od ${formatCislo(v)} Kč`,
    cena_do: (v) => `Cena do ${formatCislo(v)} Kč`,
    poe_budget_min: (v) => `PoE rozpočet min. ${v} W`,
    sfp_min: (v) => `SFP min. ${v}`,
    sfp_plus_min: (v) => `SFP+ min. ${v}`,
  };

  function vytvorStitky() {
    const polozky = [];
    for (const el of formular.elements) {
      if (!el.name || el.type === "submit") continue;
      if ((el.type === "checkbox" || el.type === "radio") && el.checked) {
        if (el.name === "poe" && el.value === "zadne") continue;
        const text = el.name === "poe" ? `${textPopisku(el)} (alespoň)` : textPopisku(el);
        polozky.push([text, () => {
          if (el.type === "radio") formular.querySelector('input[name="poe"][value="zadne"]').checked = true;
          else el.checked = false;
        }]);
      } else if (el.tagName === "SELECT" && el.value && el.name !== "razeni") {
        const text = el.name === "porty_min" ? `Min. ${el.value} portů` : el.selectedOptions[0].textContent;
        polozky.push([text, () => (el.value = "")]);
      } else if (el.type === "number" && el.value !== "") {
        polozky.push([POPISY[el.name](el.value), () => (el.value = "")]);
      }
    }
    stitky.replaceChildren(...polozky.map(([text, zrusit]) => {
      const li = document.createElement("li");
      const tlacitko = document.createElement("button");
      tlacitko.type = "button";
      tlacitko.textContent = `${text} ×`;
      tlacitko.setAttribute("aria-label", `Zrušit filtr: ${text}`);
      tlacitko.addEventListener("click", () => { zrusit(); nacti(); });
      li.append(tlacitko);
      return li;
    }));
    if (tlacitkoOtevrit) {
      tlacitkoOtevrit.textContent = polozky.length ? `Filtry (${polozky.length}) ▾` : "Filtry ▾";
    }
  }

  let posledniPozadavek = 0;

  async function nacti() {
    const p = parametry();
    const cislo = ++posledniPozadavek;
    vytvorStitky();
    aktualizujNadpis();
    history.replaceState(null, "", p.size ? `/katalog?${p}` : "/katalog");   // filtr je vidět v adrese
    try {
      const odpoved = await fetch(`/api/produkty?${p}`, { headers: { Accept: "application/json" } });
      if (cislo !== posledniPozadavek) return;   // mezitím odešel novější požadavek
      if (odpoved.status === 422) {
        chyba.textContent = "Některá hodnota filtru je neplatná – zkontrolujte čísla ve filtru.";
        chyba.hidden = false;
        return;
      }
      if (!odpoved.ok) throw new Error(odpoved.status);
      chyba.hidden = true;
      vykresli(await odpoved.json());
    } catch {
      if (cislo !== posledniPozadavek) return;
      chyba.textContent = "Produkty se nepodařilo načíst. Zkuste to prosím znovu.";
      chyba.hidden = false;
    }
  }

  let casovac;
  formular.addEventListener("change", nacti);
  formular.addEventListener("input", (e) => {
    if (e.target.type !== "number") return;
    clearTimeout(casovac);
    casovac = setTimeout(nacti, 400);
  });
  formular.addEventListener("submit", (e) => { e.preventDefault(); nacti(); });
  razeni.addEventListener("change", nacti);

  document.querySelectorAll("[data-zrusit-filtry]").forEach((odkaz) =>
    odkaz.addEventListener("click", (e) => {
      e.preventDefault();
      for (const el of formular.elements) {
        if (el.type === "checkbox") el.checked = false;
        else if (el.type === "number") el.value = "";
        else if (el.tagName === "SELECT" && el.name !== "razeni") el.value = "";
      }
      formular.querySelector('input[name="poe"][value="zadne"]').checked = true;
      nacti();
    }));

  function nastavPanel(otevreny) {
    panel.toggleAttribute("data-otevreny", otevreny);
    tlacitkoOtevrit?.setAttribute("aria-expanded", String(otevreny));
    document.body.toggleAttribute("data-bez-posunu", otevreny);
    if (!otevreny) {
      tlacitkoOtevrit?.focus({ preventScroll: true });
      posunNaVysledky();
    }
  }
  tlacitkoOtevrit?.addEventListener("click", () => nastavPanel(true));
  document.querySelectorAll("[data-zavrit-filtry]").forEach((b) => b.addEventListener("click", () => nastavPanel(false)));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && panel.hasAttribute("data-otevreny")) nastavPanel(false);
  });

  vytvorStitky();
})();
