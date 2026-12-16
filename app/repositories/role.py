"""Role uživatelů s časovou platností (tabulky uzivatelske_role a role_uzivatele)."""
import sqlite3

from app.database import ted

# role se všude vypisují v tomto pořadí (zákazník, správce, administrátor)
PORADI = "CASE r.kod WHEN 'zakaznik' THEN 1 WHEN 'spravce' THEN 2 WHEN 'admin' THEN 3 ELSE 4 END"


def aktualni(db: sqlite3.Connection, uzivatel_id: int) -> list[dict]:
    # všechny role, které uživatel má právě teď (může jich mít víc najednou)
    nyni = ted()
    return db.execute(
        """SELECT r.kod, r.nazev
             FROM role_uzivatele ru
             JOIN uzivatelske_role r ON r.id = ru.role_id
            WHERE ru.uzivatel_id = ?
              AND ru.platne_od <= ?                              -- už začala
              AND (ru.platne_do IS NULL OR ru.platne_do > ?)     -- ještě neskončila
            ORDER BY """ + PORADI,
        (uzivatel_id, nyni, nyni),
    ).fetchall()


def prirad(db: sqlite3.Connection, uzivatel_id: int, kod: str) -> None:
    db.execute(
        """INSERT INTO role_uzivatele (uzivatel_id, role_id, platne_od)
           SELECT ?, id, ? FROM uzivatelske_role WHERE kod = ?""",
        (uzivatel_id, ted(), kod),
    )


def vsechny(db: sqlite3.Connection) -> list[dict]:
    return db.execute("SELECT r.kod, r.nazev FROM uzivatelske_role r ORDER BY " + PORADI).fetchall()


def historie(db: sqlite3.Connection, uzivatel_id: int) -> list[dict]:
    return db.execute(
        """SELECT r.nazev, ru.platne_od, ru.platne_do
             FROM role_uzivatele ru JOIN uzivatelske_role r ON r.id = ru.role_id
            WHERE ru.uzivatel_id = ? ORDER BY ru.platne_od DESC, ru.id DESC""",
        (uzivatel_id,),
    ).fetchall()


def nastav(db: sqlite3.Connection, uzivatel_id: int, nove: set[str]) -> None:
    # odebraným rolím skončí platnost, přidané začnou platit teď; historie zůstává
    nyni = ted()
    platne = db.execute(
        """SELECT ru.id, ru.platne_od, r.kod FROM role_uzivatele ru
             JOIN uzivatelske_role r ON r.id = ru.role_id
            WHERE ru.uzivatel_id = ? AND ru.platne_do IS NULL""", (uzivatel_id,)
    ).fetchall()
    for p in platne:
        if p["kod"] in nove:
            continue
        if p["platne_od"] >= nyni:       # role přidaná v téže sekundě ještě neplatila, jen ji smažeme
            db.execute("DELETE FROM role_uzivatele WHERE id = ?", (p["id"],))
        else:
            db.execute("UPDATE role_uzivatele SET platne_do = ? WHERE id = ?", (nyni, p["id"]))
    for kod in nove - {p["kod"] for p in platne}:
        prirad(db, uzivatel_id, kod)
