"""Ukázková data pro vývoj a předvedení aplikace."""
import sqlite3
import sys
from datetime import datetime, timedelta

from app.security import hash_hesla

KATEGORIE = ["Switche", "Routery", "SFP moduly", "Příslušenství"]
VYROBCI = ["SkřítekNet", "PortLabs", "VlnaNet"]
PROTOKOLY = ["OSPF", "BGP", "RIP"]

PRODUKTY = [
    ("SW-8-LITE", "SkřítekNet SW-8 Lite", "Switche", "SkřítekNet", 1290, 8, 1000, "zadne", None, 0, 0, 0, 25, 5, 1, [],
     "Nespravovatelný 8portový gigabitový switch do kanceláře nebo domácnosti. Tichý provoz bez ventilátoru."),
    ("SW-8P", "SkřítekNet SW-8P", "Switche", "SkřítekNet", 2490, 8, 1000, "poe", 65, 1, 0, 0, 12, 3, 1, [],
     "Malý switch s PoE pro napájení IP telefonů a kamer. Jeden SFP slot pro optický uplink."),
    ("PL-16P", "PortLabs PL-16P", "Switche", "PortLabs", 5990, 16, 1000, "poe_plus", 150, 2, 0, 0, 6, 2, 1, [],
     "Spravovatelný 16portový switch s PoE+ a dvěma SFP sloty. Vhodný pro menší pobočky."),
    ("SW-24P-10G", "SkřítekNet SW-24P", "Switche", "SkřítekNet", 12990, 24, 1000, "poe_plus", 370, 0, 4, 1, 15, 3, 1, ["OSPF", "RIP"],
     "Spravovatelný 24portový switch s PoE+ pro napájení kamer, access pointů a IP telefonů. Čtyři SFP+ sloty "
     "pro 10G uplink, podpora statického routování a OSPF. Vhodný do racku 19\"."),
    ("SW-24P-LITE", "SkřítekNet SW-24P-Lite", "Switche", "SkřítekNet", 8490, 24, 1000, "poe_plus", 195, 0, 2, 0, 4, 3, 1, [],
     "Úspornější varianta 24portového PoE+ switche s menším rozpočtem PoE a dvěma SFP+ sloty."),
    ("SW-48P-10G", "SkřítekNet SW-48P", "Switche", "SkřítekNet", 24900, 48, 1000, "poe_plus", 740, 0, 4, 1, 0, 2, 1, ["OSPF", "RIP"],
     "48portový L3 switch s vysokým rozpočtem PoE+ pro větší sítě s mnoha kamerami a access pointy."),
    ("SW-24MP", "SkřítekNet SW-24MP", "Switche", "SkřítekNet", 19990, 24, 2500, "poe_plus", 400, 0, 4, 1, 7, 2, 1, ["OSPF", "RIP"],
     "Multigigabitový switch s porty 2,5 Gb/s pro moderní Wi-Fi access pointy."),
    ("SW-24P-X", "SkřítekNet SW-24P-X", "Switche", "SkřítekNet", 14490, 24, 1000, "poe_plus", 370, 0, 4, 1, 2, 3, 1, ["OSPF"],
     "Rozšířená verze SW-24P s redundantním napájením."),
    ("SW-28P", "SkřítekNet SW-28P", "Switche", "SkřítekNet", 15990, 24, 1000, "poe_plus", 410, 0, 4, 1, 9, 2, 1, ["OSPF", "RIP"],
     "24 PoE+ portů a čtyři SFP+ sloty, celkem 28 rozhraní. Vhodný jako přístupový switch do racku."),
    ("PL-24G", "PortLabs PL-24G", "Switche", "PortLabs", 4490, 24, 1000, "zadne", None, 4, 0, 0, 10, 3, 1, [],
     "Spravovatelný gigabitový switch bez PoE se čtyřmi SFP sloty."),
    ("VN-48X", "VlnaNet VN-48X", "Switche", "VlnaNet", 59900, 48, 10000, "zadne", None, 0, 6, 1, 2, 1, 1, ["OSPF", "BGP"],
     "Páteřní 10G switch pro serverovny: 48 metalických portů 10 Gb/s a šest SFP+ slotů."),
    ("PL-8XG", "PortLabs PL-8XG", "Switche", "PortLabs", 17490, 8, 10000, "zadne", None, 0, 2, 0, 3, 1, 1, [],
     "Kompaktní 10G switch pro propojení serverů a datových úložišť."),
    ("SW-8-OLD", "SkřítekNet SW-8 (starý)", "Switche", "SkřítekNet", 2490, 8, 1000, "zadne", None, 0, 0, 0, 0, 0, 0, [],
     "Starší model, již se neprodává."),
    ("RT-5G-L3", "SkřítekNet RT-5G", "Routery", "SkřítekNet", 9990, 5, 1000, "zadne", None, 1, 0, 1, 6, 2, 1, ["OSPF", "BGP", "RIP"],
     "Firemní router s pěti gigabitovými porty, SFP slotem a podporou dynamického routování."),
    ("RT-5GP", "SkřítekNet RT-5GP", "Routery", "SkřítekNet", 6490, 5, 1000, "poe", 30, 1, 0, 1, 8, 2, 1, ["OSPF", "RIP"],
     "Router s PoE výstupem pro napájení jednoho access pointu nebo kamery."),
    ("RT-10X", "SkřítekNet RT-10X", "Routery", "SkřítekNet", 18990, 10, 1000, "zadne", None, 2, 2, 1, 4, 1, 1, ["OSPF", "BGP", "RIP"],
     "Výkonný router pro pobočky s 10G uplinky a podporou BGP pro připojení k více poskytovatelům."),
    ("VN-R2500", "VlnaNet VN-R2500", "Routery", "VlnaNet", 12490, 8, 2500, "zadne", None, 0, 1, 1, 5, 2, 1, ["OSPF", "BGP"],
     "Router s porty 2,5 Gb/s pro rychlé optické připojení k internetu."),
    ("PL-R5", "PortLabs PL-R5 Home", "Routery", "PortLabs", 2190, 5, 1000, "zadne", None, 0, 0, 1, 20, 5, 1, ["RIP"],
     "Jednoduchý router pro malé kanceláře a domácnosti."),
    ("VN-CORE16", "VlnaNet VN-Core 16", "Routery", "VlnaNet", 89000, 4, 1000, "zadne", None, 0, 12, 1, 1, 1, 1, ["OSPF", "BGP", "RIP"],
     "Páteřní router s dvanácti SFP+ sloty pro datová centra a poskytovatele připojení."),
    ("SFP-1G-SX", "SkřítekNet SFP 1G SX", "SFP moduly", "SkřítekNet", 390, 0, 1000, "zadne", None, 0, 0, 0, 40, 10, 1, [],
     "Optický modul 1 Gb/s pro multimode vlákno do 550 m, konektor LC."),
    ("SFP-1G-LX", "SkřítekNet SFP 1G LX", "SFP moduly", "SkřítekNet", 590, 0, 1000, "zadne", None, 0, 0, 0, 25, 10, 1, [],
     "Optický modul 1 Gb/s pro singlemode vlákno do 10 km, konektor LC."),
    ("SFP-1G-T", "SkřítekNet SFP 1G RJ45", "SFP moduly", "SkřítekNet", 490, 0, 1000, "zadne", None, 0, 0, 0, 18, 5, 1, [],
     "Metalický modul 1 Gb/s s konektorem RJ45 pro kabel do 100 m."),
    ("SFP-10G-SR", "SkřítekNet SFP+ 10G SR", "SFP moduly", "SkřítekNet", 1290, 0, 10000, "zadne", None, 0, 0, 0, 2, 5, 1, [],
     "Optický modul 10 Gb/s pro multimode vlákno do 300 m, konektor LC."),
    ("SFP-10G-LR", "SkřítekNet SFP+ 10G LR", "SFP moduly", "SkřítekNet", 2190, 0, 10000, "zadne", None, 0, 0, 0, 12, 4, 1, [],
     "Optický modul 10 Gb/s pro singlemode vlákno do 10 km, konektor LC."),
    ("DAC-10G-1M", "SFP+ DAC kabel 1 m", "SFP moduly", "SkřítekNet", 690, 0, 10000, "zadne", None, 0, 0, 0, 30, 5, 1, [],
     "Přímý měděný kabel se dvěma SFP+ konektory pro propojení sousedních zařízení."),
    ("DAC-10G-3M", "SFP+ DAC kabel 3 m", "SFP moduly", "SkřítekNet", 890, 0, 10000, "zadne", None, 0, 0, 0, 15, 5, 1, [],
     "Přímý měděný kabel SFP+ o délce 3 m pro propojení zařízení v jednom racku."),
    ("PL-SFP-10G-T", "PortLabs SFP+ 10G RJ45", "SFP moduly", "PortLabs", 1990, 0, 10000, "zadne", None, 0, 0, 0, 6, 2, 1, [],
     "Metalický modul 10 Gb/s s konektorem RJ45 pro kabel Cat6a do 30 m."),
    ("RACK-EARS-19", "Rackové uši 19\"", "Příslušenství", "SkřítekNet", 390, 0, None, "zadne", None, 0, 0, 0, 50, 10, 1, [],
     "Montážní sada pro upevnění switche do racku 19\" včetně šroubů."),
    ("PATCH-C6-1M", "Patch kabel Cat6 1 m", "Příslušenství", "PortLabs", 49, 0, None, "zadne", None, 0, 0, 0, 300, 50, 1, [],
     "Síťový kabel kategorie 6 s konektory RJ45, délka 1 m."),
    ("PATCH-C6A-3M", "Patch kabel Cat6a 3 m", "Příslušenství", "PortLabs", 119, 0, None, "zadne", None, 0, 0, 0, 120, 30, 1, [],
     "Stíněný kabel kategorie 6a pro 10 Gb/s, délka 3 m."),
    ("POE-INJ-30", "PoE+ injektor 30 W", "Příslušenství", "VlnaNet", 790, 2, 1000, "poe_plus", 30, 0, 0, 0, 14, 4, 1, [],
     "Napájí jedno zařízení přes PoE+ tam, kde switch PoE nemá."),
]

MODUL_POZNAMKA = {
    "SFP-1G-SX": "multimode do 550 m", "SFP-1G-LX": "singlemode do 10 km", "SFP-1G-T": "metalický, do 100 m",
    "SFP-10G-SR": "multimode do 300 m", "SFP-10G-LR": "singlemode do 10 km",
    "DAC-10G-1M": "propojení dvou zařízení", "DAC-10G-3M": "propojení zařízení v racku",
    "PL-SFP-10G-T": "metalický, Cat6a do 30 m",
}

SLUZBY = [
    ("Návrh sítě", "Analyzujeme vaše požadavky a navrhneme topologii sítě, rozdělení do VLAN a vhodné prvky – "
                   "switche, routery i SFP moduly z naší nabídky."),
    ("Instalace a konfigurace", "Zapojíme a nakonfigurujeme síťové prvky, nastavíme VLAN, routování "
                                "(OSPF, statické trasy) a napájení zařízení přes PoE."),
    ("Servisní podpora", "Pravidelná kontrola a aktualizace firmwaru, monitoring a rychlá pomoc při výpadku sítě."),
    ("Audit stávající sítě", "Prověříme vaši současnou síť, najdeme slabá místa a doporučíme úpravy "
                             "nebo výměnu zastaralých prvků."),
]

UZIVATELE = [
    ("admin@skritek.cz", "Admin123!", "Eva Svobodová", "+420 555 123 456", None, None, None, None, "admin"),
    ("jan.novak@firma.cz", "Zakaznik123!", "Jan Novák", "+420 777 123 456", "12345678", "Zemědělská 1", "Brno", "613 00", "zakaznik"),
    ("spravce@skritek.cz", "Spravce123!", "Martin Král", "+420 555 987 654", None, None, None, None, "spravce"),
]


def nahraj_ukazkova_data(conn: sqlite3.Connection) -> None:
    pred_mesicem = (datetime.now() - timedelta(days=30)).isoformat(sep=" ", timespec="seconds")

    role_id = {r["kod"]: r["id"] for r in conn.execute("SELECT id, kod FROM uzivatelske_role")}

    for email, heslo, jmeno, tel, ico, ulice, mesto, psc, role in UZIVATELE:
        cur = conn.execute(
            "INSERT INTO uzivatele (email, jmeno, telefon, ico, heslo_hash, ulice, mesto, psc, vytvoreno) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (email, jmeno, tel, ico, hash_hesla(heslo), ulice, mesto, psc, pred_mesicem))
        conn.execute("INSERT INTO role_uzivatele (uzivatel_id, role_id, platne_od) VALUES (?, ?, ?)",
                     (cur.lastrowid, role_id[role], pred_mesicem))

    conn.executemany("INSERT INTO kategorie (nazev) VALUES (?)", [(k,) for k in KATEGORIE])
    conn.executemany("INSERT INTO vyrobci (nazev) VALUES (?)", [(v,) for v in VYROBCI])
    conn.executemany("INSERT INTO routovaci_protokoly (nazev) VALUES (?)", [(p,) for p in PROTOKOLY])
    kat = {r["nazev"]: r["id"] for r in conn.execute("SELECT id, nazev FROM kategorie")}
    vyr = {r["nazev"]: r["id"] for r in conn.execute("SELECT id, nazev FROM vyrobci")}
    prot = {r["nazev"]: r["id"] for r in conn.execute("SELECT id, nazev FROM routovaci_protokoly")}

    produkty = {}
    for (sku, nazev, k, v, cena, porty, rychlost, poe, budget, sfp, sfp_plus, l3,
         skladem, min_z, aktivni, protokoly, popis) in PRODUKTY:
        cur = conn.execute(
            "INSERT INTO produkty (sku, nazev, popis, cena, kategorie_id, vyrobce_id, porty_rj45, rychlost_portu, "
            "poe_typ, poe_budget_w, sfp_sloty, sfp_plus_sloty, l3, skladem_ks, min_zasoba, aktivni) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (sku, nazev, popis, cena, kat[k], vyr[v], porty, rychlost, poe, budget, sfp, sfp_plus, l3,
             skladem, min_z, aktivni))
        pid = cur.lastrowid
        produkty[sku] = (pid, dict(kategorie=k, sfp=sfp, sfp_plus=sfp_plus, porty=porty, aktivni=aktivni))
        for p in protokoly:
            conn.execute("INSERT INTO produkt_protokoly (produkt_id, protokol_id) VALUES (?, ?)", (pid, prot[p]))
        if skladem > 0:
            conn.execute("INSERT INTO pohyby_skladu (produkt_id, typ, zmena_ks, vytvoreno, poznamka) "
                         "VALUES (?, 'naskladneni', ?, ?, 'počáteční stav skladu')", (pid, skladem, pred_mesicem))

    zarizeni = [(sku, pid, d) for sku, (pid, d) in produkty.items()
                if d["kategorie"] in ("Switche", "Routery") and d["aktivni"]]
    dvojice = []
    for sku, (mid, md) in produkty.items():
        if sku not in MODUL_POZNAMKA:
            continue
        je_10g = sku.startswith(("SFP-10G", "DAC-10G", "PL-SFP-10G"))
        for _, zid, zd in zarizeni:
            if zd["sfp_plus"] > 0:
                slot = "do SFP+ slotů"
            elif zd["sfp"] > 0 and not je_10g:
                slot = "do SFP slotů"
            else:
                continue
            dvojice.append((zid, mid, f"{slot}, {MODUL_POZNAMKA[sku]}"))
    usi_id = produkty["RACK-EARS-19"][0]
    for _, zid, zd in zarizeni:
        if zd["porty"] >= 24 or zd["sfp_plus"] >= 6:
            dvojice.append((zid, usi_id, "montáž do racku 19\""))
    for a, b, pozn in dvojice:
        conn.execute("INSERT INTO kompatibilita (produkt_id, kompatibilni_id, poznamka) VALUES (?, ?, ?)",
                     (min(a, b), max(a, b), pozn))

    conn.executemany("INSERT INTO sluzby (nazev, popis, poradi) VALUES (?, ?, ?)",
                     [(n, p, i + 1) for i, (n, p) in enumerate(SLUZBY)])


if __name__ == "__main__":
    from app.database import DB_PATH, init_db
    if "--reset" in sys.argv and DB_PATH.exists():
        DB_PATH.unlink()
        print(f"Smazána databáze {DB_PATH}")
    init_db()
    print(f"Databáze připravena: {DB_PATH}")
