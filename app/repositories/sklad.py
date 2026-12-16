"""Sklad: přehled zásob, ruční pohyby a historie."""
from app.database import ted


def prehled(db, hledat: str = "", jen_pod_minimem: bool = False) -> list[dict]:
    sql = """SELECT id, sku, nazev, skladem_ks, min_zasoba, aktivni,
                    skladem_ks < min_zasoba AS pod_minimem
               FROM produkty
              WHERE (nazev LIKE ? OR sku LIKE ?)"""
    if jen_pod_minimem:
        sql += " AND skladem_ks < min_zasoba"
    return db.execute(sql + " ORDER BY pod_minimem DESC, nazev", (f"%{hledat}%", f"%{hledat}%")).fetchall()


def zapis_pohyb(db, produkt_id: int, typ: str, zmena_ks: int, poznamka: str | None) -> bool:
    cur = db.execute(
        # změní stav jen tehdy, když neklesne pod nulu
        "UPDATE produkty SET skladem_ks = skladem_ks + ? WHERE id = ? AND skladem_ks + ? >= 0",
        (zmena_ks, produkt_id, zmena_ks),
    )
    if cur.rowcount != 1:
        return False
    db.execute(
        "INSERT INTO pohyby_skladu (produkt_id, objednavka_id, typ, zmena_ks, vytvoreno, poznamka) VALUES (?, NULL, ?, ?, ?, ?)",
        (produkt_id, typ, zmena_ks, ted(), poznamka),
    )
    return True


def historie(db, produkt_id: int) -> list[dict]:
    return db.execute(
        """SELECT vytvoreno, typ, zmena_ks, objednavka_id, poznamka
             FROM pohyby_skladu WHERE produkt_id = ? ORDER BY id DESC""",
        (produkt_id,),
    ).fetchall()
