"""SQL pro tabulku kompatibilita."""


def pro_produkt(db, produkt_id: int, jen_aktivni: bool = True) -> list[dict]:
    return db.execute(
        f"""
        SELECT p.id, p.sku, p.nazev, p.cena, p.aktivni, k.id AS kompatibilita_id, k.poznamka
          FROM kompatibilita k
          JOIN produkty p
            -- dvojice je uložená jednou: vezmi z ní ten druhý produkt
            ON p.id = CASE WHEN k.produkt_id = ? THEN k.kompatibilni_id ELSE k.produkt_id END
         WHERE (k.produkt_id = ? OR k.kompatibilni_id = ?)
           {"AND p.aktivni = 1" if jen_aktivni else ""}
         ORDER BY p.nazev
        """,
        (produkt_id, produkt_id, produkt_id),
    ).fetchall()


def pridej(db, produkt_a: int, produkt_b: int, poznamka: str | None) -> None:
    mensi, vetsi = sorted((produkt_a, produkt_b))   # menší id vždy první
    db.execute("INSERT INTO kompatibilita (produkt_id, kompatibilni_id, poznamka) VALUES (?, ?, ?)",
               (mensi, vetsi, poznamka))


def odeber(db, kompatibilita_id: int, produkt_id: int) -> bool:
    cur = db.execute("DELETE FROM kompatibilita WHERE id = ? AND (produkt_id = ? OR kompatibilni_id = ?)",
                     (kompatibilita_id, produkt_id, produkt_id))
    return cur.rowcount == 1
