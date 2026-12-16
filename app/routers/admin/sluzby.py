"""Administrace služeb – texty na stránce Služby a na úvodu."""
from typing import Annotated, Optional

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse

from app import validace
from app.dependencies import Db, SluzbaOr404
from app.repositories import sluzby
from app.routers.admin._spolecne import presmeruj
from app.templating import templates

router = APIRouter()

_HLASKY = {"vytvorena": "Služba byla přidána.", "ulozena": "Služba byla uložena.", "smazana": "Služba byla smazána."}


@router.get("/sluzby", response_class=HTMLResponse, summary="Služby")
def seznam(request: Request, db: Db, hledat: str = "", hlaska: Optional[str] = None):
    return templates.TemplateResponse(request, "admin/sluzby.html", {
        "aktivni": "sluzby", "hledat": hledat,
        "sluzby": sluzby.hledej(db, hledat.strip()), "hlaska": _HLASKY.get(hlaska),
    })


def _formular(request: Request, sluzba: Optional[dict], hodnoty: dict, chyby: dict | None = None, status: int = 200):
    return templates.TemplateResponse(request, "admin/sluzba_formular.html", {
        "aktivni": "sluzby", "sluzba": sluzba, "hodnoty": hodnoty, "chyby": chyby or {},
    }, status_code=status)


@router.get("/sluzby/nova", response_class=HTMLResponse, summary="Nová služba")
def nova(request: Request, db: Db):
    posledni = max((s["poradi"] for s in sluzby.vsechny(db)), default=0)
    return _formular(request, None, {"poradi": posledni + 1})


@router.post("/sluzby/nova", response_class=HTMLResponse, summary="Vytvořit službu")
def vytvorit(request: Request, db: Db, nazev: Annotated[str, Form()] = "",
             popis: Annotated[str, Form()] = "", poradi: Annotated[str, Form()] = ""):
    data, chyby = validace.sluzba(nazev, popis, poradi)
    if chyby:
        return _formular(request, None, data, chyby, status=422)
    sluzby.vytvor(db, data)
    return presmeruj("/admin/sluzby", hlaska="vytvorena")


@router.get("/sluzby/{sluzba_id}", response_class=HTMLResponse, summary="Úprava služby")
def upravit(request: Request, sluzba: SluzbaOr404):
    return _formular(request, sluzba, sluzba)


@router.post("/sluzby/{sluzba_id}", response_class=HTMLResponse, summary="Uložit službu")
def ulozit(request: Request, db: Db, sluzba: SluzbaOr404, nazev: Annotated[str, Form()] = "",
           popis: Annotated[str, Form()] = "", poradi: Annotated[str, Form()] = ""):
    data, chyby = validace.sluzba(nazev, popis, poradi)
    if chyby:
        return _formular(request, sluzba, data, chyby, status=422)
    sluzby.uprav(db, sluzba["id"], data)
    return presmeruj("/admin/sluzby", hlaska="ulozena")


@router.post("/sluzby/{sluzba_id}/smazat", summary="Smazat službu")
def smazat(db: Db, sluzba: SluzbaOr404):
    sluzby.smaz(db, sluzba["id"])
    return presmeruj("/admin/sluzby", hlaska="smazana")
