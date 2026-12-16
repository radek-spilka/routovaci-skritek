"""SQL pro číselníky: kategorie, výrobci a routovací protokoly (hodnoty do filtru katalogu)."""


def kategorie_s_poctem(db) -> list[dict]:
    return db.execute(
        """
        SELECT k.id, k.nazev, COUNT(p.id) AS pocet
          FROM kategorie k
          LEFT JOIN produkty p ON p.kategorie_id = k.id AND p.aktivni = 1
         GROUP BY k.id
         ORDER BY k.id
        """
    ).fetchall()


def vyrobci(db) -> list[dict]:
    return db.execute("SELECT id, nazev FROM vyrobci ORDER BY nazev").fetchall()


def protokoly(db) -> list[dict]:
    return db.execute("SELECT id, nazev FROM routovaci_protokoly ORDER BY nazev").fetchall()


_TABULKY = {"kategorie": ("kategorie", "kategorie_id"), "vyrobci": ("vyrobci", "vyrobce_id")}


def seznam_s_poctem(db, typ: str, hledat: str = "") -> list[dict]:
    tabulka, sloupec = _TABULKY[typ]
    return db.execute(
        f"""SELECT c.id, c.nazev, COUNT(p.id) AS pocet
              FROM {tabulka} c LEFT JOIN produkty p ON p.{sloupec} = c.id
             WHERE c.nazev LIKE ?
             GROUP BY c.id ORDER BY c.nazev""",
        (f"%{hledat}%",),
    ).fetchall()


def nazev_existuje(db, typ: str, nazev: str, krome_id: int | None = None) -> bool:
    return db.execute(
        f"SELECT 1 FROM {_TABULKY[typ][0]} WHERE nazev = ? COLLATE NOCASE AND id IS NOT ?",
        (nazev, krome_id),
    ).fetchone() is not None


def vytvor(db, typ: str, nazev: str) -> None:
    db.execute(f"INSERT INTO {_TABULKY[typ][0]} (nazev) VALUES (?)", (nazev,))


def prejmenuj(db, typ: str, polozka_id: int, nazev: str) -> bool:
    cur = db.execute(f"UPDATE {_TABULKY[typ][0]} SET nazev = ? WHERE id = ?", (nazev, polozka_id))
    return cur.rowcount == 1


def smaz(db, typ: str, polozka_id: int) -> bool:
    cur = db.execute(f"DELETE FROM {_TABULKY[typ][0]} WHERE id = ?", (polozka_id,))
    return cur.rowcount == 1
