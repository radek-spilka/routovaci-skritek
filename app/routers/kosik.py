"""Košík zákazníka."""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse

from app.dependencies import Db, Zakaznik, nacti_hlavicku
from app.repositories import kosik, produkty
from app.schemas import PolozkaDoKosiku, PolozkaKosiku, StavKosiku, ZmenaMnozstvi
from app.templating import cena, templates

router = APIRouter(tags=["Košík"], dependencies=[Depends(nacti_hlavicku)])
api = APIRouter(prefix="/api/kosik", tags=["Košík – API"])


def stranka_kosiku(request: Request, db: Db, user: dict, *, hodnoty: dict | None = None,
                   chyby: dict | None = None, chyba: str | None = None,
                   problemy: dict | None = None, status: int = 200):
    return templates.TemplateResponse(request, "kosik.html", {
        "polozky": kosik.polozky(db, user["id"]),
        "souhrn": kosik.souhrn(db, user["id"]),
        "hodnoty": hodnoty if hodnoty is not None else user,
        "chyby": chyby or {},
        "chyba": chyba,
        "problemy": problemy or {},
    }, status_code=status)


@router.get("/kosik", response_class=HTMLResponse, summary="Košík")
def stranka(request: Request, db: Db, user: Zakaznik):
    return stranka_kosiku(request, db, user)


def _stav(db: Db, uzivatel_id: int, produkt_id: int | None = None) -> StavKosiku:
    s = kosik.souhrn(db, uzivatel_id)
    polozka = None
    if produkt_id is not None:
        p = next((p for p in kosik.polozky(db, uzivatel_id) if p["produkt_id"] == produkt_id), None)
        if p:
            polozka = PolozkaKosiku(produkt_id=p["produkt_id"], nazev=p["nazev"], mnozstvi=p["mnozstvi"],
                                    mezisoucet_text=cena(p["mezisoucet"]))
    return StavKosiku(pocet_kusu=s["pocet_kusu"], pocet_polozek=s["pocet_polozek"],
                      celkem_text=cena(s["celkem"]), polozka=polozka)


@api.post("", response_model=StavKosiku, summary="Přidat do košíku")
def pridat(data: PolozkaDoKosiku, db: Db, user: Zakaznik):
    p = produkty.podle_id(db, data.produkt_id)
    if p is None or not p["aktivni"]:
        raise HTTPException(status_code=404, detail="Produkt nenalezen.")
    if p["skladem_ks"] == 0:
        raise HTTPException(status_code=409, detail="Produkt momentálně není skladem.")
    v_kosiku = next((x["mnozstvi"] for x in kosik.polozky(db, user["id"]) if x["produkt_id"] == data.produkt_id), 0)
    if v_kosiku + data.mnozstvi > p["skladem_ks"]:                 # víc, než je skladem, do košíku nepustíme
        raise HTTPException(status_code=409, detail=f"Skladem je jen {p['skladem_ks']} ks (v košíku už máte {v_kosiku} ks).")
    kosik.pridej(db, user["id"], data.produkt_id, data.mnozstvi)   # id uživatele vždy z tokenu
    return _stav(db, user["id"], data.produkt_id)


@api.put("/{produkt_id}", response_model=StavKosiku, summary="Změnit množství v košíku")
def zmenit(produkt_id: int, data: ZmenaMnozstvi, db: Db, user: Zakaznik):
    p = produkty.podle_id(db, produkt_id)
    if p is not None and data.mnozstvi > p["skladem_ks"]:          # množství nesmí přesáhnout sklad
        raise HTTPException(status_code=409, detail=f"Skladem je jen {p['skladem_ks']} ks.")
    if not kosik.nastav_mnozstvi(db, user["id"], produkt_id, data.mnozstvi):
        raise HTTPException(status_code=404, detail="Produkt v košíku není.")
    return _stav(db, user["id"], produkt_id)


@api.delete("/{produkt_id}", response_model=StavKosiku, summary="Odebrat z košíku")
def odebrat(produkt_id: int, db: Db, user: Zakaznik):
    if not kosik.odeber(db, user["id"], produkt_id):
        raise HTTPException(status_code=404, detail="Produkt v košíku není.")
    return _stav(db, user["id"])
