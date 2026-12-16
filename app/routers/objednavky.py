"""Objednávky zákazníka."""
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app import validace
from app.dependencies import Db, Zakaznik, nacti_hlavicku
from app.repositories import kosik, objednavky
from app.routers.kosik import stranka_kosiku
from app.templating import templates

router = APIRouter(tags=["Objednávky"], dependencies=[Depends(nacti_hlavicku)])

_HLASKY = {
    "odeslana": "Děkujeme, objednávka byla odeslána. Zaplacení převodem potvrdí administrátor.",
    "zrusena": "Objednávka byla zrušena a zboží se vrátilo na sklad.",
}


def _vlastni_objednavka(db: Db, objednavka_id: int, user: dict) -> dict:
    o = objednavky.detail(db, objednavka_id)
    if o is None or o["uzivatel_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Objednávka nenalezena")   # cizí = jako neexistující
    return o


def _stranka(request: Request, db: Db, user: dict, vybrana: Optional[dict], *,
             hlaska: str | None = None, chyba: str | None = None, status: int = 200):
    return templates.TemplateResponse(request, "objednavky.html", {
        "objednavky": objednavky.pro_uzivatele(db, user["id"]),
        "vybrana": vybrana,
        "stavy": objednavky.STAVY,
        "hlaska": hlaska,
        "chyba": chyba,
    }, status_code=status)


@router.get("/objednavky", response_class=HTMLResponse, summary="Moje objednávky")
def moje_objednavky(request: Request, db: Db, user: Zakaznik):
    seznam = objednavky.pro_uzivatele(db, user["id"])
    vybrana = objednavky.detail(db, seznam[0]["id"]) if seznam else None
    return _stranka(request, db, user, vybrana)


@router.get("/objednavky/{objednavka_id}", response_class=HTMLResponse, summary="Detail objednávky")
def detail_objednavky(request: Request, db: Db, user: Zakaznik, objednavka_id: int,
                      hlaska: Optional[str] = None):
    return _stranka(request, db, user, _vlastni_objednavka(db, objednavka_id, user),
                    hlaska=_HLASKY.get(hlaska))


@router.post("/objednavky", response_class=HTMLResponse, summary="Vytvořit objednávku")
def vytvorit(request: Request, db: Db, user: Zakaznik,
             jmeno: Annotated[str, Form()] = "",
             telefon: Annotated[str, Form()] = "",
             ico: Annotated[str, Form()] = "",
             ulice: Annotated[str, Form()] = "",
             mesto: Annotated[str, Form()] = "",
             psc: Annotated[str, Form()] = ""):
    napsane = {"jmeno": jmeno, "telefon": telefon, "ico": ico, "ulice": ulice, "mesto": mesto, "psc": psc}
    polozky = kosik.polozky(db, user["id"])

    if not polozky:
        return stranka_kosiku(request, db, user, hodnoty=napsane, chyba="Košík je prázdný.", status=400)

    udaje, chyby = validace.dorucovaci_udaje(**napsane)
    if chyby:
        return stranka_kosiku(request, db, user, hodnoty=napsane, chyby=chyby,
                              chyba="Doplňte prosím doručovací údaje.", status=422)

    problemy = {}
    for p in polozky:
        if not p["aktivni"]:
            problemy[p["produkt_id"]] = "už se neprodává – odeberte ho prosím"
        elif p["mnozstvi"] > p["skladem_ks"]:
            problemy[p["produkt_id"]] = f"skladem jen {p['skladem_ks']} ks" if p["skladem_ks"] else "není skladem"
    if problemy:
        seznam = "; ".join(f"{p['nazev']} – {problemy[p['produkt_id']]}" for p in polozky if p["produkt_id"] in problemy)
        return stranka_kosiku(request, db, user, hodnoty=napsane, problemy=problemy,
                              chyba=f"Nedostatek kusů na skladě: {seznam}. Upravte prosím košík.", status=409)

    try:
        objednavka_id = objednavky.vytvor(db, user["id"], udaje, polozky)
    except objednavky.NedostatekZbozi as e:
        db.rollback()        # vrátit vše, co se už zapsalo
        return stranka_kosiku(request, db, user, hodnoty=napsane, status=409,
                              chyba=f"Nedostatek kusů na skladě: {e}. Upravte prosím košík.")
    return RedirectResponse(f"/objednavky/{objednavka_id}?hlaska=odeslana", status_code=303)


@router.post("/objednavky/{objednavka_id}/zrusit", response_class=HTMLResponse,
             summary="Zrušit objednávku (jen stav „nová“)")
def zrusit(request: Request, db: Db, user: Zakaznik, objednavka_id: int):
    o = _vlastni_objednavka(db, objednavka_id, user)
    if not objednavky.zrus(db, objednavka_id, povolene_stavy=("nova",)):
        return _stranka(request, db, user, o, status=409,
                        chyba="Objednávku už nelze zrušit – zákazník ji může zrušit jen ve stavu „nová“.")
    return RedirectResponse(f"/objednavky/{objednavka_id}?hlaska=zrusena", status_code=303)
