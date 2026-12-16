"""Administrace kategorií a výrobců."""
import sqlite3
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse

from app import validace
from app.dependencies import Db
from app.repositories import ciselniky
from app.routers.admin._spolecne import presmeruj
from app.templating import templates

router = APIRouter()

Typ = Literal["kategorie", "vyrobci"]
_NAZVY = {"kategorie": "Kategorie", "vyrobci": "Výrobce"}

_HLASKY = {
    "pridano": "Položka byla přidána.",
    "ulozeno": "Název byl změněn.",
    "smazano": "Položka byla smazána.",
}


def _stranka(request: Request, db: Db, *, hledat: str = "", upravit: str = "", hlaska: str | None = None,
             chyba: dict | None = None, status: int = 200):
    return templates.TemplateResponse(request, "admin/ciselniky.html", {
        "aktivni": "kategorie",
        "hledat": hledat,
        "upravit": upravit,
        "seznamy": {typ: ciselniky.seznam_s_poctem(db, typ, hledat.strip()) for typ in ("kategorie", "vyrobci")},
        "nazvy": _NAZVY,
        "hlaska": _HLASKY.get(hlaska),
        "chyba": chyba,
    }, status_code=status)


@router.get("/kategorie", response_class=HTMLResponse, summary="Kategorie a výrobci")
def stranka(request: Request, db: Db, hledat: str = "", upravit: str = "", hlaska: Optional[str] = None):
    return _stranka(request, db, hledat=hledat, upravit=upravit, hlaska=hlaska)


@router.post("/kategorie/{typ}", response_class=HTMLResponse, summary="Přidat kategorii / výrobce")
def pridat(request: Request, db: Db, typ: Typ, nazev: Annotated[str, Form()] = ""):
    text, chyby = validace.nazev(nazev)
    if chyby:
        return _stranka(request, db, status=422, chyba={"typ": typ, "id": None, "text": chyby["nazev"]})
    try:
        if ciselniky.nazev_existuje(db, typ, text):
            raise sqlite3.IntegrityError
        ciselniky.vytvor(db, typ, text)
    except sqlite3.IntegrityError:
        return _stranka(request, db, status=409, chyba={"typ": typ, "id": None, "text": f"„{text}“ už existuje."})
    return presmeruj("/admin/kategorie", hlaska="pridano")


@router.post("/kategorie/{typ}/{polozka_id}", response_class=HTMLResponse, summary="Přejmenovat")
def prejmenovat(request: Request, db: Db, typ: Typ, polozka_id: int, nazev: Annotated[str, Form()] = ""):
    text, chyby = validace.nazev(nazev)
    chyba = {"typ": typ, "id": polozka_id}
    if chyby:
        return _stranka(request, db, upravit=f"{typ}-{polozka_id}", status=422, chyba={**chyba, "text": chyby["nazev"]})
    try:
        if ciselniky.nazev_existuje(db, typ, text, krome_id=polozka_id):
            raise sqlite3.IntegrityError
        if not ciselniky.prejmenuj(db, typ, polozka_id, text):
            raise HTTPException(status_code=404)
    except sqlite3.IntegrityError:
        return _stranka(request, db, upravit=f"{typ}-{polozka_id}", status=409,
                        chyba={**chyba, "text": f"„{text}“ už existuje."})
    return presmeruj("/admin/kategorie", hlaska="ulozeno")


@router.post("/kategorie/{typ}/{polozka_id}/smazat", response_class=HTMLResponse, summary="Smazat")
def smazat(request: Request, db: Db, typ: Typ, polozka_id: int):
    try:
        if not ciselniky.smaz(db, typ, polozka_id):
            raise HTTPException(status_code=404)
    except sqlite3.IntegrityError:
        return _stranka(request, db, status=409, chyba={
            "typ": typ, "id": polozka_id,
            "text": "Nelze smazat – patří sem produkty. Nejdřív je přesuňte jinam."})
    return presmeruj("/admin/kategorie", hlaska="smazano")
