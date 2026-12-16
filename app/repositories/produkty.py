"""SQL pro tabulku produkty. Jediné místo, kde se produkty čtou z databáze."""
from app.schemas import FiltrProduktu

_SELECT = """
SELECT p.*, k.nazev AS kategorie, v.nazev AS vyrobce,
       (SELECT group_concat(nazev, ', ') FROM (
            SELECT r.nazev FROM produkt_protokoly pp
            JOIN routovaci_protokoly r ON r.id = pp.protokol_id
            WHERE pp.produkt_id = p.id ORDER BY r.nazev)) AS protokoly
  FROM produkty p
  JOIN kategorie k ON k.id = p.kategorie_id
  JOIN vyrobci v   ON v.id = p.vyrobce_id
"""

_RAZENI = {
    "cena_asc": "p.cena ASC, p.nazev",
    "cena_desc": "p.cena DESC, p.nazev",
    "nazev_asc": "p.nazev ASC",
    "nazev_desc": "p.nazev DESC",
}

_POE_ALESPON = {"poe": ("poe", "poe_plus"), "poe_plus": ("poe_plus",)}


def _otazniky(n: int) -> str:
    return ", ".join("?" * n)


def filtruj(db, f: FiltrProduktu) -> list[dict]:
    podminky = ["p.aktivni = 1"]
    parametry: list = []

    if f.kategorie:
        podminky.append(f"p.kategorie_id IN ({_otazniky(len(f.kategorie))})")
        parametry += f.kategorie
    if f.vyrobce:
        podminky.append(f"p.vyrobce_id IN ({_otazniky(len(f.vyrobce))})")
        parametry += f.vyrobce
    for protokol_id in f.protokol:
        # protokoly A ZÁROVEŇ: pro každý zvolený protokol jedna podmínka
        podminky.append("EXISTS (SELECT 1 FROM produkt_protokoly pp "
                        "WHERE pp.produkt_id = p.id AND pp.protokol_id = ?)")
        parametry.append(protokol_id)
    if f.poe in _POE_ALESPON:
        typy = _POE_ALESPON[f.poe]
        podminky.append(f"p.poe_typ IN ({_otazniky(len(typy))})")
        parametry += typy

    for sloupec, operator, hodnota in [
        ("p.cena", ">=", f.cena_od), ("p.cena", "<=", f.cena_do),
        ("p.porty_rj45", ">=", f.porty_min), ("p.rychlost_portu", ">=", f.rychlost_min),
        ("p.poe_budget_w", ">=", f.poe_budget_min),
        ("p.sfp_sloty", ">=", f.sfp_min), ("p.sfp_plus_sloty", ">=", f.sfp_plus_min),
    ]:
        if hodnota is not None:
            podminky.append(f"{sloupec} {operator} ?")
            parametry.append(hodnota)
    if f.l3:
        podminky.append("p.l3 = 1")

    # hodnoty jdou přes ?, řazení jen z pevného seznamu (ORDER BY nejde zadat parametrem)
    sql = _SELECT + " WHERE " + " AND ".join(podminky) + " ORDER BY " + _RAZENI[f.razeni]
    return db.execute(sql, parametry).fetchall()


def podle_sku(db, sku: str) -> dict | None:
    return db.execute(_SELECT + " WHERE p.sku = ?", (sku,)).fetchone()


def podle_id(db, produkt_id: int) -> dict | None:
    return db.execute(_SELECT + " WHERE p.id = ?", (produkt_id,)).fetchone()


NA_STRANKU = 10


def admin_seznam(db, hledat: str = "", kategorie_id: int | None = None,
                 i_neaktivni: bool = False, stranka: int = 1) -> tuple[list[dict], int]:
    podminky, parametry = [], []
    if hledat:
        podminky.append("(p.nazev LIKE ? OR p.sku LIKE ?)")
        parametry += [f"%{hledat}%", f"%{hledat}%"]
    if kategorie_id:
        podminky.append("p.kategorie_id = ?")
        parametry.append(kategorie_id)
    if not i_neaktivni:
        podminky.append("p.aktivni = 1")
    where = (" WHERE " + " AND ".join(podminky)) if podminky else ""
    celkem = db.execute(f"SELECT COUNT(*) AS n FROM produkty p{where}", parametry).fetchone()["n"]
    radky = db.execute(_SELECT + where + " ORDER BY k.id, p.nazev LIMIT ? OFFSET ?",
                       [*parametry, NA_STRANKU, (stranka - 1) * NA_STRANKU]).fetchall()
    return radky, celkem


def protokoly_produktu(db, produkt_id: int) -> list[int]:
    return [r["protokol_id"] for r in db.execute(
        "SELECT protokol_id FROM produkt_protokoly WHERE produkt_id = ?", (produkt_id,)).fetchall()]


_SLOUPCE_FORMULARE = ("sku", "nazev", "popis", "cena", "kategorie_id", "vyrobce_id", "porty_rj45",
                      "rychlost_portu", "poe_typ", "poe_budget_w", "sfp_sloty", "sfp_plus_sloty",
                      "l3", "min_zasoba", "aktivni")


def _uloz_protokoly(db, produkt_id: int, protokoly: list[int]) -> None:
    db.execute("DELETE FROM produkt_protokoly WHERE produkt_id = ?", (produkt_id,))
    db.executemany("INSERT INTO produkt_protokoly (produkt_id, protokol_id) VALUES (?, ?)",
                   [(produkt_id, p) for p in protokoly])


def vytvor(db, data: dict) -> int:
    sloupce = ", ".join(_SLOUPCE_FORMULARE)
    hodnoty = ", ".join(f":{s}" for s in _SLOUPCE_FORMULARE)
    cur = db.execute(f"INSERT INTO produkty ({sloupce}, skladem_ks) VALUES ({hodnoty}, 0)", data)
    _uloz_protokoly(db, cur.lastrowid, data["protokoly"])
    return cur.lastrowid


def uprav(db, produkt_id: int, data: dict) -> None:
    nastaveni = ", ".join(f"{s} = :{s}" for s in _SLOUPCE_FORMULARE)
    db.execute(f"UPDATE produkty SET {nastaveni} WHERE id = :id", {**data, "id": produkt_id})
    _uloz_protokoly(db, produkt_id, data["protokoly"])


def nastav_aktivni(db, produkt_id: int, aktivni: bool) -> None:
    db.execute("UPDATE produkty SET aktivni = ? WHERE id = ?", (int(aktivni), produkt_id))


def vsechny_pro_vyber(db) -> list[dict]:
    return db.execute("SELECT id, sku, nazev, aktivni FROM produkty ORDER BY nazev").fetchall()
