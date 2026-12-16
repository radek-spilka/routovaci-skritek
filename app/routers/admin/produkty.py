"""Administrace produktů: seznam, formulář a kompatibilita."""
import math
import sqlite3
from typing import Annotated, Optional

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError

from app import validace
from app.dependencies import Db, Formular, ProduktOr404
from app.repositories import ciselniky, kompatibilita, produkty
from app.routers.admin._spolecne import adresa, ano, presmeruj
from app.schemas import ProduktVstup
from app.templating import templates

router = APIRouter()

RYCHLOSTI = [100, 1000, 2500, 5000, 10000, 25000, 40000, 100000]

_HLASKY = {
    "vytvoren": "Produkt byl vytvořen. Kusy přidáte naskladněním v sekci Sklad.",
    "ulozen": "Změny produktu byly uloženy.",
    "deaktivovan": "Produkt deaktivován – v katalogu se už nezobrazí.",
    "aktivovan": "Produkt znovu aktivován.",
    "kompatibilita": "Kompatibilita přidána – zobrazí se u obou produktů.",
    "odebrano": "Kompatibilita odebrána.",
}


@router.get("/produkty", response_class=HTMLResponse, summary="Seznam produktů")
def seznam(request: Request, db: Db,
           hledat: str = "", kategorie: str = "", neaktivni: str = "",
           stranka: Annotated[int, Query(ge=1)] = 1, hlaska: Optional[str] = None):
    kategorie = int(kategorie) if kategorie.isdigit() else None
    neaktivni = ano(neaktivni)
    radky, celkem = produkty.admin_seznam(db, hledat.strip(), kategorie, neaktivni, stranka)
    pocet_stranek = max(1, math.ceil(celkem / produkty.NA_STRANKU))
    filtr = {"hledat": hledat, "kategorie": kategorie, "neaktivni": neaktivni}
    return templates.TemplateResponse(request, "admin/produkty.html", {
        "aktivni": "produkty",
        "produkty": radky, "celkem": celkem, "filtr": filtr, "stranka": stranka,
        "stranky": [(n, adresa("/admin/produkty", **filtr, stranka=n)) for n in range(1, pocet_stranek + 1)],
        "kategorie": ciselniky.kategorie_s_poctem(db),
        "hlaska": _HLASKY.get(hlaska),
    })


@router.post("/produkty/{produkt_id}/aktivni", summary="Aktivovat / deaktivovat produkt")
def prepnout_aktivni(produkt: ProduktOr404, db: Db,
                     aktivni: Annotated[bool, Form()],
                     hledat: Annotated[str, Form()] = "", kategorie: Annotated[str, Form()] = "",
                     neaktivni: Annotated[str, Form()] = "", stranka: Annotated[str, Form()] = ""):
    produkty.nastav_aktivni(db, produkt["id"], aktivni)
    cil = adresa("/admin/produkty", hledat=hledat, kategorie=kategorie, neaktivni=neaktivni,
                 stranka=stranka, hlaska="aktivovan" if aktivni else "deaktivovan")
    # Kotva #produkt-<id>: prohlížeč po načtení sjede zpět na řádek, kde se klikalo
    return RedirectResponse(f"{cil}#produkt-{produkt['id']}", status_code=303)


def _formular(request: Request, db: Db, produkt: Optional[dict], hodnoty: dict, *,
              chyby: dict | None = None, hlaska: str | None = None, chyba_kompat: str | None = None,
              status: int = 200):
    return templates.TemplateResponse(request, "admin/produkt_formular.html", {
        "aktivni": "produkty",
        "produkt": produkt,
        "hodnoty": hodnoty,
        "chyby": chyby or {},
        "hlaska": hlaska,
        "kategorie": ciselniky.kategorie_s_poctem(db),
        "vyrobci": ciselniky.vyrobci(db),
        "protokoly": ciselniky.protokoly(db),
        "rychlosti": RYCHLOSTI,
        "kompatibilni": kompatibilita.pro_produkt(db, produkt["id"], jen_aktivni=False) if produkt else [],
        "vsechny_produkty": produkty.vsechny_pro_vyber(db) if produkt else [],
        "chyba_kompat": chyba_kompat,
    }, status_code=status)


def _hodnoty_z_formulare(formular) -> dict:
    return {**formular, "protokoly": formular.getlist("protokoly")}


def _uloz(request: Request, db: Db, formular, produkt: Optional[dict]):
    hodnoty = _hodnoty_z_formulare(formular)
    try:
        data = ProduktVstup.model_validate(hodnoty).model_dump()
    except ValidationError as e:
        return _formular(request, db, produkt, hodnoty, chyby=validace.chyby_pydanticu(e), status=422)
    try:
        if produkt is None:
            produkt_id = produkty.vytvor(db, data)
        else:
            produkt_id = produkt["id"]
            produkty.uprav(db, produkt_id, data)
    except sqlite3.IntegrityError as e:
        db.rollback()
        if "UNIQUE" in str(e):
            return _formular(request, db, produkt, hodnoty, chyby={"sku": "Toto SKU už existuje."}, status=409)
        return _formular(request, db, produkt, hodnoty, status=422,
                         chyby={"kategorie_id": "Vyberte kategorii a výrobce ze seznamu."})
    return presmeruj(f"/admin/produkty/{produkt_id}", hlaska="vytvoren" if produkt is None else "ulozen")


@router.get("/produkty/novy", response_class=HTMLResponse, summary="Nový produkt")
def novy(request: Request, db: Db):
    vychozi = {"aktivni": True, "poe_typ": "zadne", "porty_rj45": 0, "sfp_sloty": 0,
               "sfp_plus_sloty": 0, "min_zasoba": 0, "protokoly": []}
    return _formular(request, db, None, vychozi)


@router.post("/produkty/novy", response_class=HTMLResponse, summary="Vytvořit produkt")
def vytvorit(request: Request, db: Db, formular: Formular):
    return _uloz(request, db, formular, None)


@router.get("/produkty/{produkt_id}", response_class=HTMLResponse, summary="Úprava produktu")
def upravit(request: Request, db: Db, produkt: ProduktOr404, hlaska: Optional[str] = None):
    hodnoty = {**produkt, "protokoly": produkty.protokoly_produktu(db, produkt["id"])}
    return _formular(request, db, produkt, hodnoty, hlaska=_HLASKY.get(hlaska))


@router.post("/produkty/{produkt_id}", response_class=HTMLResponse, summary="Uložit produkt")
def ulozit(request: Request, db: Db, produkt: ProduktOr404, formular: Formular):
    return _uloz(request, db, formular, produkt)


@router.post("/produkty/{produkt_id}/kompatibilita", response_class=HTMLResponse,
             summary="Přidat kompatibilitu")
def pridat_kompatibilitu(request: Request, db: Db, produkt: ProduktOr404,
                         kompatibilni_id: Annotated[str, Form()] = "",
                         poznamka: Annotated[str, Form()] = ""):
    def chyba(text: str, status: int):
        hodnoty = {**produkt, "protokoly": produkty.protokoly_produktu(db, produkt["id"])}
        return _formular(request, db, produkt, hodnoty, chyba_kompat=text, status=status)

    if not kompatibilni_id.isdigit() or produkty.podle_id(db, int(kompatibilni_id)) is None:
        return chyba("Vyberte produkt ze seznamu.", 422)
    if int(kompatibilni_id) == produkt["id"]:
        return chyba("Produkt nemůže být kompatibilní sám se sebou.", 422)
    try:
        kompatibilita.pridej(db, produkt["id"], int(kompatibilni_id), poznamka.strip()[:200] or None)
    except sqlite3.IntegrityError:
        return chyba("Tato kompatibilita už existuje.", 409)
    return presmeruj(f"/admin/produkty/{produkt['id']}", hlaska="kompatibilita")


@router.post("/produkty/{produkt_id}/kompatibilita/{kompatibilita_id}/odebrat",
             summary="Odebrat kompatibilitu")
def odebrat_kompatibilitu(db: Db, produkt: ProduktOr404, kompatibilita_id: int):
    kompatibilita.odeber(db, kompatibilita_id, produkt["id"])
    return presmeruj(f"/admin/produkty/{produkt['id']}", hlaska="odebrano")
