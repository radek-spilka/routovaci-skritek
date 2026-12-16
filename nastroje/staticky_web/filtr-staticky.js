// Statická verze katalogu: místo serveru (GET /api/produkty) filtruje data/produkty.json přímo v prohlížeči.
// Podmínky odpovídají funkci filtruj() v app/repositories/produkty.py.
(() => {
  let data;
  const nactiData = () => (data ??= fetch("data/produkty.json").then((r) => r.json()));

  const POE_ALESPON = { poe: ["poe", "poe_plus"], poe_plus: ["poe_plus"] };
  const MINIMA = [            // [parametr filtru, sloupec produktu, porovnání]
    ["cena_od", "cena", ">="], ["cena_do", "cena", "<="],
    ["porty_min", "porty_rj45", ">="], ["rychlost_min", "rychlost_portu", ">="],
    ["poe_budget_min", "poe_budget_w", ">="],
    ["sfp_min", "sfp_sloty", ">="], ["sfp_plus_min", "sfp_plus_sloty", ">="],
  ];
  const podleNazvu = (a, b) => a.nazev.localeCompare(b.nazev, "cs");
  const RAZENI = {
    cena_asc: (a, b) => a.cena - b.cena || podleNazvu(a, b),
    cena_desc: (a, b) => b.cena - a.cena || podleNazvu(a, b),
    nazev_asc: podleNazvu,
    nazev_desc: (a, b) => podleNazvu(b, a),
  };

  window.filtrujStaticky = async (p) => {
    const cisla = (nazev) => p.getAll(nazev).map(Number);
    const kategorie = cisla("kategorie"), vyrobci = cisla("vyrobce"), protokoly = cisla("protokol");
    const poe = POE_ALESPON[p.get("poe")];

    const vysledek = (await nactiData()).filter((x) =>
      (!kategorie.length || kategorie.includes(x.kategorie_id)) &&
      (!vyrobci.length || vyrobci.includes(x.vyrobce_id)) &&
      protokoly.every((id) => x.protokoly.includes(id)) &&          // všechny vybrané protokoly
      (!poe || poe.includes(x.poe_typ)) &&
      (p.get("l3") !== "true" || x.l3 === 1) &&
      MINIMA.every(([parametr, sloupec, op]) => {
        if (!p.has(parametr)) return true;
        const hodnota = Number(p.get(parametr));
        if (x[sloupec] == null) return false;                       // jako NULL v SQL
        return op === ">=" ? x[sloupec] >= hodnota : x[sloupec] <= hodnota;
      }));
    vysledek.sort(RAZENI[p.get("razeni")] ?? RAZENI.cena_asc);

    // stejný tvar jako odpověď fetch(), takže katalog.js zůstává skoro beze změny
    return { ok: true, status: 200, json: async () => ({ pocet: vysledek.length, produkty: vysledek }) };
  };

  // filtr z adresy, např. odkaz z úvodní stránky katalog.html?kategorie=1
  addEventListener("DOMContentLoaded", () => {
    const p = new URLSearchParams(location.search);
    if (!p.size) return;
    const formular = document.getElementById("filtr");
    for (const el of formular.elements) {
      if (!el.name || !p.has(el.name)) continue;
      if (el.type === "checkbox" || el.type === "radio") el.checked = p.getAll(el.name).includes(el.value);
      else el.value = p.get(el.name);
    }
    formular.dispatchEvent(new Event("change"));
  });
})();
