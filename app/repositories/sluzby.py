"""SQL pro tabulku sluzby (texty IT služeb na webu)."""


def vsechny(db, limit: int | None = None) -> list[dict]:
    sql = "SELECT id, nazev, popis, poradi FROM sluzby ORDER BY poradi, id"
    if limit is not None:
        return db.execute(sql + " LIMIT ?", (limit,)).fetchall()
    return db.execute(sql).fetchall()


def podle_id(db, sluzba_id: int) -> dict | None:
    return db.execute("SELECT id, nazev, popis, poradi FROM sluzby WHERE id = ?", (sluzba_id,)).fetchone()


def hledej(db, hledat: str = "") -> list[dict]:
    return db.execute(
        "SELECT id, nazev, popis, poradi FROM sluzby WHERE nazev LIKE ? OR popis LIKE ? ORDER BY poradi, id",
        (f"%{hledat}%", f"%{hledat}%"),
    ).fetchall()


def vytvor(db, data: dict) -> None:
    db.execute("INSERT INTO sluzby (nazev, popis, poradi) VALUES (:nazev, :popis, :poradi)", data)


def uprav(db, sluzba_id: int, data: dict) -> None:
    db.execute("UPDATE sluzby SET nazev = :nazev, popis = :popis, poradi = :poradi WHERE id = :id",
               {**data, "id": sluzba_id})


def smaz(db, sluzba_id: int) -> bool:
    return db.execute("DELETE FROM sluzby WHERE id = ?", (sluzba_id,)).rowcount == 1
