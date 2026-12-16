"""Nastavení šablon Jinja2 a pomocné filtry pro výpis hodnot v češtině."""
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

from fastapi import Request
from fastapi.templating import Jinja2Templates

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"


def prihlaseny_uzivatel(request: Request) -> dict:
    # každá šablona dostane přihlášeného uživatele a počet kusů v košíku (hlavička)
    return {
        "user": getattr(request.state, "user", None),
        "pocet_v_kosiku": getattr(request.state, "pocet_v_kosiku", 0),
    }


templates = Jinja2Templates(directory=APP_DIR / "templates", context_processors=[prihlaseny_uzivatel])

NBSP = " "


def cena(hodnota: int | None) -> str:
    if hodnota is None:
        return ""
    return f"{hodnota:,}".replace(",", NBSP) + f"{NBSP}Kč"


def rychlost(mbps: int | None) -> str:
    if not mbps:
        return "–"
    if mbps >= 1000:
        gb = mbps / 1000
        text = f"{gb:g}".replace(".", ",")
        return f"{text}{NBSP}Gb/s"
    return f"{mbps}{NBSP}Mb/s"


POE_NAZVY = {"zadne": "Žádné", "poe": "PoE", "poe_plus": "PoE+"}


def poe(typ: str | None) -> str:
    return POE_NAZVY.get(typ or "zadne", typ or "")


def obrazek_produktu(sku: str) -> str:
    for pripona in ("jpg", "png", "webp"):
        if (STATIC_DIR / "img" / "produkty" / f"{sku}.{pripona}").exists():
            return f"/static/img/produkty/{sku}.{pripona}"
    return "/static/img/zastupny.svg"


def souhrn_parametru(p: dict) -> list[str]:
    radek1, radek2 = [], []
    if p["kategorie"] == "SFP moduly":
        radek1.append(f"Modul {rychlost(p['rychlost_portu'])}")
    elif p["porty_rj45"]:
        radek1.append(f"{p['porty_rj45']}× {rychlost(p['rychlost_portu'])}")
    if p["poe_typ"] != "zadne":
        radek1.append(f"{poe(p['poe_typ'])} {p['poe_budget_w']}{NBSP}W")
    if p["sfp_sloty"]:
        radek2.append(f"{p['sfp_sloty']}× SFP")
    if p["sfp_plus_sloty"]:
        radek2.append(f"{p['sfp_plus_sloty']}× SFP+")
    if p["l3"]:
        radek2.append("L3")
    return [" · ".join(r) for r in (radek1, radek2) if r]


def dostupnost(skladem_ks: int) -> str:
    return f"✓ Skladem {skladem_ks}{NBSP}ks" if skladem_ks > 0 else "✗ Není skladem"


def pocet_produktu(n: int) -> str:
    if n == 1:
        return "1 produkt"
    if 2 <= n <= 4:
        return f"{n} produkty"
    return f"{n} produktů"


def produkt_vypis(p: dict) -> dict:
    return {
        "id": p["id"], "sku": p["sku"], "nazev": p["nazev"],
        "cena": p["cena"], "cena_text": cena(p["cena"]),
        "kategorie": p["kategorie"], "vyrobce": p["vyrobce"],
        "skladem_ks": p["skladem_ks"], "dostupnost": dostupnost(p["skladem_ks"]),
        "parametry": souhrn_parametru(p),
        "obrazek": obrazek_produktu(p["sku"]),
        "url": f"/produkt/{p['sku']}",
    }


_STAVY = {"nova": "nová", "zaplacena": "zaplacená", "odeslana": "odeslaná",
          "dorucena": "doručená", "zrusena": "zrušená"}


def stav(kod: str) -> str:
    return _STAVY.get(kod, kod)


_TYPY_POHYBU = {"naskladneni": "naskladnění", "prodej": "prodej", "storno": "storno", "korekce": "korekce"}


def typ_pohybu(kod: str) -> str:
    return _TYPY_POHYBU.get(kod, kod)


def zmena(n: int) -> str:
    return f"+{n}" if n > 0 else f"−{abs(n)}"


def adresa(cesta: str, **parametry) -> str:
    vyplnene = {k: v for k, v in parametry.items() if v not in (None, "", False, 0)}
    return f"{cesta}?{urlencode(vyplnene)}" if vyplnene else cesta


def moznosti(radky: list[dict]) -> list[tuple]:
    return [(r["id"], r["nazev"]) for r in radky]


def datum(iso: str) -> str:
    d = datetime.fromisoformat(iso)
    return f"{d.day}. {d.month}. {d.year}"


def datum_cas(iso: str) -> str:
    d = datetime.fromisoformat(iso)
    return f"{datum(iso)} v {d.hour}:{d.minute:02d}"


templates.env.filters["cena"] = cena
templates.env.filters["rychlost"] = rychlost
templates.env.filters["poe"] = poe
templates.env.filters["dostupnost"] = dostupnost
templates.env.filters["pocet_produktu"] = pocet_produktu
templates.env.filters["stav"] = stav
templates.env.filters["typ_pohybu"] = typ_pohybu
templates.env.filters["zmena"] = zmena
templates.env.filters["moznosti"] = moznosti
templates.env.filters["datum"] = datum
templates.env.filters["datum_cas"] = datum_cas
templates.env.globals["obrazek_produktu"] = obrazek_produktu
templates.env.globals["adresa"] = adresa
