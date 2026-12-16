"""Objednávky (tabulky objednavky, polozky_objednavky) a s nimi spojené pohyby skladu."""
import sqlite3
from typing import Optional

from app.database import ted

STAVY = ("nova", "zaplacena", "odeslana", "dorucena")


class NedostatekZbozi(Exception):
    pass


def vytvor(db: sqlite3.Connection, uzivatel_id: int, udaje: dict, polozky: list[dict]) -> int:
    celkem = sum(p["cena"] * p["mnozstvi"] for p in polozky)
    cur = db.execute(
        """INSERT INTO objednavky (uzivatel_id, vytvoreno, stav, jmeno, telefon, ico, ulice, mesto, psc, celkova_cena)
           VALUES (:uzivatel_id, :vytvoreno, 'nova', :jmeno, :telefon, :ico, :ulice, :mesto, :psc, :celkem)""",
        {**udaje, "uzivatel_id": uzivatel_id, "vytvoreno": ted(), "celkem": celkem},
    )
    objednavka_id = cur.lastrowid

    for p in polozky:
        upd = db.execute(
            # odečte jen tehdy, když je dost kusů → sklad nikdy pod nulu
            "UPDATE produkty SET skladem_ks = skladem_ks - ? WHERE id = ? AND aktivni = 1 AND skladem_ks >= ?",
            (p["mnozstvi"], p["produkt_id"], p["mnozstvi"]),
        )
        if upd.rowcount != 1:
            raise NedostatekZbozi(p["nazev"])
        db.execute(
            "INSERT INTO polozky_objednavky (objednavka_id, produkt_id, mnozstvi, cena_za_kus) VALUES (?, ?, ?, ?)",
            (objednavka_id, p["produkt_id"], p["mnozstvi"], p["cena"]),
        )
        db.execute(
            """INSERT INTO pohyby_skladu (produkt_id, objednavka_id, typ, zmena_ks, vytvoreno, poznamka)
               VALUES (?, ?, 'prodej', ?, ?, ?)""",
            (p["produkt_id"], objednavka_id, -p["mnozstvi"], ted(), f"Objednávka #{objednavka_id}"),
        )

    db.execute("DELETE FROM polozky_kosiku WHERE uzivatel_id = ?", (uzivatel_id,))
    return objednavka_id


def pro_uzivatele(db: sqlite3.Connection, uzivatel_id: int) -> list[dict]:
    return db.execute(
        "SELECT id, vytvoreno, stav, celkova_cena FROM objednavky WHERE uzivatel_id = ? ORDER BY id DESC",
        (uzivatel_id,),
    ).fetchall()


def detail(db: sqlite3.Connection, objednavka_id: int) -> Optional[dict]:
    o = db.execute("SELECT * FROM objednavky WHERE id = ?", (objednavka_id,)).fetchone()
    if o:
        o["polozky"] = db.execute(
            """SELECT po.produkt_id, po.mnozstvi, po.cena_za_kus, p.nazev, p.sku
                 FROM polozky_objednavky po
                 JOIN produkty p ON p.id = po.produkt_id
                WHERE po.objednavka_id = ?
                ORDER BY po.id""",
            (objednavka_id,),
        ).fetchall()
    return o


def zrus(db: sqlite3.Connection, objednavka_id: int, povolene_stavy: tuple[str, ...]) -> bool:
    otazniky = ", ".join("?" * len(povolene_stavy))
    cur = db.execute(
        f"UPDATE objednavky SET stav = 'zrusena' WHERE id = ? AND stav IN ({otazniky})",
        (objednavka_id, *povolene_stavy),
    )
    if cur.rowcount != 1:
        return False
    polozky = db.execute(
        "SELECT produkt_id, mnozstvi FROM polozky_objednavky WHERE objednavka_id = ?", (objednavka_id,)
    ).fetchall()
    for p in polozky:
        db.execute("UPDATE produkty SET skladem_ks = skladem_ks + ? WHERE id = ?", (p["mnozstvi"], p["produkt_id"]))
        db.execute(
            """INSERT INTO pohyby_skladu (produkt_id, objednavka_id, typ, zmena_ks, vytvoreno, poznamka)
               VALUES (?, ?, 'storno', ?, ?, ?)""",
            (p["produkt_id"], objednavka_id, p["mnozstvi"], ted(), f"Zrušení objednávky #{objednavka_id}"),
        )
    return True


PRECHODY = {
    "nova": ("zaplacena", "zrusena"),
    "zaplacena": ("odeslana", "zrusena"),
    "odeslana": ("dorucena", "zrusena"),
    "dorucena": (),
    "zrusena": (),
}


def admin_seznam(db, stav: str = "", hledat: str = "") -> list[dict]:
    podminky, parametry = [], []
    if stav:
        podminky.append("o.stav = ?")
        parametry.append(stav)
    if hledat:
        cislo = hledat.lstrip("#")
        podminky.append("(u.email LIKE ? OR o.id = ?)")
        parametry += [f"%{hledat}%", int(cislo) if cislo.isdigit() else -1]
    where = (" WHERE " + " AND ".join(podminky)) if podminky else ""
    return db.execute(
        f"""SELECT o.id, o.vytvoreno, o.stav, o.celkova_cena, u.email
              FROM objednavky o JOIN uzivatele u ON u.id = o.uzivatel_id{where}
             ORDER BY o.id DESC""",
        parametry,
    ).fetchall()


def zmen_stav(db, objednavka_id: int, novy_stav: str) -> bool:
    o = db.execute("SELECT stav FROM objednavky WHERE id = ?", (objednavka_id,)).fetchone()
    if o is None or novy_stav not in PRECHODY[o["stav"]]:
        return False
    if novy_stav == "zrusena":
        return zrus(db, objednavka_id, povolene_stavy=("nova", "zaplacena", "odeslana"))
    cur = db.execute("UPDATE objednavky SET stav = ? WHERE id = ? AND stav = ?",
                     (novy_stav, objednavka_id, o["stav"]))
    return cur.rowcount == 1
