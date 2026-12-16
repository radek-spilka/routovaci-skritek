"""Košík zákazníka (tabulka polozky_kosiku). Košík je v databázi, takže vydrží"""
import sqlite3


def pocet_kusu(db: sqlite3.Connection, uzivatel_id: int) -> int:
    return db.execute(
        "SELECT COALESCE(SUM(mnozstvi), 0) AS n FROM polozky_kosiku WHERE uzivatel_id = ?",
        (uzivatel_id,),
    ).fetchone()["n"]


def polozky(db: sqlite3.Connection, uzivatel_id: int) -> list[dict]:
    return db.execute(
        """SELECT k.produkt_id, k.mnozstvi,
                  p.sku, p.nazev, p.cena, p.skladem_ks, p.aktivni,
                  p.cena * k.mnozstvi AS mezisoucet
             FROM polozky_kosiku k
             JOIN produkty p ON p.id = k.produkt_id
            WHERE k.uzivatel_id = ?
            ORDER BY k.id""",
        (uzivatel_id,),
    ).fetchall()


def souhrn(db: sqlite3.Connection, uzivatel_id: int) -> dict:
    return db.execute(
        """SELECT COUNT(*) AS pocet_polozek,
                  COALESCE(SUM(k.mnozstvi), 0) AS pocet_kusu,
                  COALESCE(SUM(k.mnozstvi * p.cena), 0) AS celkem
             FROM polozky_kosiku k
             JOIN produkty p ON p.id = k.produkt_id
            WHERE k.uzivatel_id = ?""",
        (uzivatel_id,),
    ).fetchone()


def pridej(db: sqlite3.Connection, uzivatel_id: int, produkt_id: int, mnozstvi: int) -> None:
    db.execute(
        """INSERT INTO polozky_kosiku (uzivatel_id, produkt_id, mnozstvi) VALUES (?, ?, ?)
           ON CONFLICT (uzivatel_id, produkt_id) DO UPDATE SET mnozstvi = mnozstvi + excluded.mnozstvi""",
        (uzivatel_id, produkt_id, mnozstvi),
    )


def nastav_mnozstvi(db: sqlite3.Connection, uzivatel_id: int, produkt_id: int, mnozstvi: int) -> bool:
    cur = db.execute(
        "UPDATE polozky_kosiku SET mnozstvi = ? WHERE uzivatel_id = ? AND produkt_id = ?",
        (mnozstvi, uzivatel_id, produkt_id),
    )
    return cur.rowcount == 1


def odeber(db: sqlite3.Connection, uzivatel_id: int, produkt_id: int) -> bool:
    cur = db.execute(
        "DELETE FROM polozky_kosiku WHERE uzivatel_id = ? AND produkt_id = ?",
        (uzivatel_id, produkt_id),
    )
    return cur.rowcount == 1
