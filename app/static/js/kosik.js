// Košík přes fetch: přidání z katalogu a detailu, změna množství a odebrání na stránce košíku.
(() => {
  const oznameni = document.createElement("div");
  oznameni.className = "oznameni";
  oznameni.setAttribute("aria-live", "polite");
  document.body.append(oznameni);
  let casovac;

  function ukaz(text, jeChyba = false) {
    const p = document.createElement("p");
    p.setAttribute("role", jeChyba ? "alert" : "status");
    p.textContent = text;
    oznameni.replaceChildren(p);
    clearTimeout(casovac);
    casovac = setTimeout(() => oznameni.replaceChildren(), 4000);
  }

  async function api(metoda, url, telo) {
    const odpoved = await fetch(url, {
      method: metoda,
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: telo ? JSON.stringify(telo) : undefined,
    });
    if (odpoved.status === 401) {
      location.href = "/login?nutne=1";
      throw new Error("Přihlášení vypršelo.");
    }
    const data = await odpoved.json().catch(() => ({}));
    if (!odpoved.ok) {
      throw new Error(typeof data.detail === "string" ? data.detail : "Zadejte platné množství.");
    }
    return data;
  }

  function aktualizujHlavicku(stav) {
    document.querySelectorAll("[data-pocet-kosik]").forEach((el) => (el.textContent = stav.pocet_kusu));
    document.querySelector('a[href="/kosik"]')?.setAttribute("aria-label", `Košík, počet kusů: ${stav.pocet_kusu}`);
  }

  async function pridej(produktId, mnozstvi, tlacitko) {
    tlacitko.disabled = true;
    try {
      const stav = await api("POST", "/api/kosik", { produkt_id: Number(produktId), mnozstvi: Number(mnozstvi) });
      aktualizujHlavicku(stav);
      ukaz(`Přidáno do košíku: ${stav.polozka.nazev} (${mnozstvi} ks).`);
    } catch (chyba) {
      ukaz(chyba.message, true);
    } finally {
      tlacitko.disabled = false;
    }
  }

  // karty v katalogu vznikají po filtrování znovu → posloucháme na celém dokumentu
  document.addEventListener("click", (e) => {
    const tlacitko = e.target.closest("button[data-do-kosiku]");
    if (tlacitko) pridej(tlacitko.dataset.doKosiku, 1, tlacitko);
  });

  document.addEventListener("submit", (e) => {
    const formular = e.target.closest("form[data-do-kosiku]");
    if (!formular) return;
    e.preventDefault();
    pridej(formular.dataset.doKosiku, formular.elements.mnozstvi.value, formular.querySelector("button"));
  });

  const tabulka = document.querySelector("table.kosik");
  if (!tabulka) return;

  function prepisSouhrn(stav) {
    aktualizujHlavicku(stav);
    document.querySelectorAll("[data-celkem]").forEach((el) => (el.textContent = stav.celkem_text));
    document.querySelector("[data-souhrn-polozky]").textContent = `${stav.pocet_polozek} (${stav.pocet_kusu} ks)`;
  }

  tabulka.addEventListener("change", async (e) => {
    const vstup = e.target.closest("input[data-mnozstvi]");
    if (!vstup) return;
    const radek = vstup.closest("tr");
    try {
      const stav = await api("PUT", `/api/kosik/${radek.dataset.produkt}`, { mnozstvi: Number(vstup.value) });
      radek.querySelector("[data-mezisoucet]").textContent = stav.polozka.mezisoucet_text;
      vstup.defaultValue = vstup.value;
      radek.removeAttribute("data-problem");
      radek.querySelector(".chyba-pole")?.remove();
      prepisSouhrn(stav);
    } catch (chyba) {
      vstup.value = vstup.defaultValue;
      ukaz(chyba.message, true);
    }
  });

  tabulka.addEventListener("click", async (e) => {
    const tlacitko = e.target.closest("button[data-odebrat]");
    if (!tlacitko) return;
    const radek = tlacitko.closest("tr");
    try {
      const stav = await api("DELETE", `/api/kosik/${radek.dataset.produkt}`);
      if (stav.pocet_polozek === 0) {
        location.href = "/kosik";
        return;
      }
      radek.remove();
      prepisSouhrn(stav);
      ukaz("Položka byla odebrána z košíku.");
    } catch (chyba) {
      ukaz(chyba.message, true);
    }
  });
})();
