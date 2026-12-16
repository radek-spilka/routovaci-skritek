"""Tabulka uzivatele – jediné místo s SQL pro uživatele."""
import sqlite3
from typing import Optional

from app.database import ted
from app.repositories.role import PORADI

_SLOUPCE = "id, email, jmeno, telefon, ico, ulice, mesto, psc, vytvoreno"


def podle_id(db: sqlite3.Connection, uzivatel_id: int) -> Optional[dict]:
    return db.execute(f"SELECT {_SLOUPCE} FROM uzivatele WHERE id = ?", (uzivatel_id,)).fetchone()


def podle_emailu_s_heslem(db: sqlite3.Connection, email: str) -> Optional[dict]:
    return db.execute(f"SELECT {_SLOUPCE}, heslo_hash FROM uzivatele WHERE email = ?", (email,)).fetchone()


def heslo_hash(db: sqlite3.Connection, uzivatel_id: int) -> str:
    return db.execute("SELECT heslo_hash FROM uzivatele WHERE id = ?", (uzivatel_id,)).fetchone()["heslo_hash"]


def email_existuje(db: sqlite3.Connection, email: str) -> bool:
    return db.execute("SELECT 1 FROM uzivatele WHERE email = ?", (email,)).fetchone() is not None


def vytvor(db: sqlite3.Connection, email: str, jmeno: str, heslo_hash: str) -> int:
    cur = db.execute(
        "INSERT INTO uzivatele (email, jmeno, heslo_hash, vytvoreno) VALUES (?, ?, ?, ?)",
        (email, jmeno, heslo_hash, ted()),
    )
    return cur.lastrowid


def uloz_profil(db: sqlite3.Connection, uzivatel_id: int, udaje: dict) -> None:
    db.execute(
        """UPDATE uzivatele
              SET jmeno = :jmeno, telefon = :telefon, ico = :ico,
                  ulice = :ulice, mesto = :mesto, psc = :psc
            WHERE id = :id""",
        {**udaje, "id": uzivatel_id},
    )


def zmen_heslo(db: sqlite3.Connection, uzivatel_id: int, novy_hash: str) -> None:
    db.execute("UPDATE uzivatele SET heslo_hash = ? WHERE id = ?", (novy_hash, uzivatel_id))


def admin_seznam(db, hledat: str = "", role_kod: str = "") -> list[dict]:
    nyni = ted()
    # víc rolí jednoho uživatele se spojí do jednoho řádku (GROUP_CONCAT), seřazené podle role.PORADI
    sql = f"""SELECT u.id, u.email, u.jmeno,
                     (SELECT GROUP_CONCAT(nazev, ', ') FROM (
                         SELECT r.nazev FROM role_uzivatele ru JOIN uzivatelske_role r ON r.id = ru.role_id
                          WHERE ru.uzivatel_id = u.id AND ru.platne_od <= ?
                            AND (ru.platne_do IS NULL OR ru.platne_do > ?)
                          ORDER BY {PORADI})) AS role_nazev,
                     (SELECT MAX(ru.platne_od) FROM role_uzivatele ru
                       WHERE ru.uzivatel_id = u.id AND ru.platne_do IS NULL) AS platne_od
                FROM uzivatele u
               WHERE (u.email LIKE ? OR u.jmeno LIKE ?)"""
    parametry = [nyni, nyni, f"%{hledat}%", f"%{hledat}%"]
    if role_kod:
        sql += """ AND EXISTS (SELECT 1 FROM role_uzivatele x JOIN uzivatelske_role y ON y.id = x.role_id
                               WHERE x.uzivatel_id = u.id AND y.kod = ? AND x.platne_od <= ?
                                 AND (x.platne_do IS NULL OR x.platne_do > ?))"""
        parametry += [role_kod, nyni, nyni]
    return db.execute(sql + " ORDER BY u.email", parametry).fetchall()
