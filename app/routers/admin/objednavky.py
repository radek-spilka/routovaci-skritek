"""Administrace objednávek: seznam, detail a změna stavu."""
from typing import Annotated, Optional

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse

from app.dependencies import Db, ObjednavkaOr404
from app.repositories import objednavky as repo
from app.routers.admin._spolecne import presmeruj
from app.templating import templates

router = APIRouter()


def _stranka(request: Request, db: Db, *, stav: str = "", hledat: str = "", vybrana_id: Optional[int] = None,
             hlaska: str | None = None, chyba: str | None = None, status: int = 200):
    seznam = repo.admin_seznam(db, stav if stav in repo.PRECHODY else "", hledat.strip())
    if vybrana_id is None and seznam:
        vybrana_id = seznam[0]["id"]
    vybrana = repo.detail(db, vybrana_id) if vybrana_id else None
    if vybrana:
        vybrana["email"] = db.execute("SELECT email FROM uzivatele WHERE id = ?",
                                      (vybrana["uzivatel_id"],)).fetchone()["email"]
    return templates.TemplateResponse(request, "admin/objednavky.html", {
        "aktivni": "objednavky",
        "filtr": {"stav": stav, "hledat": hledat},
        "objednavky": seznam,
        "vybrana": vybrana,
        "stavy": (*repo.STAVY, "zrusena"),
        "prechody": repo.PRECHODY,
        "hlaska": hlaska,
        "chyba": chyba,
    }, status_code=status)


@router.get("/objednavky", response_class=HTMLResponse, summary="Objednávky")
def stranka(request: Request, db: Db, stav: str = "", hledat: str = "",
            id: Optional[int] = None, hlaska: Optional[str] = None):
    return _stranka(request, db, stav=stav, hledat=hledat, vybrana_id=id,
                    hlaska="Stav objednávky byl změněn." if hlaska == "stav" else None)


@router.post("/objednavky/{objednavka_id}/stav", response_class=HTMLResponse, summary="Změna stavu objednávky")
def zmenit_stav(request: Request, db: Db, objednavka: ObjednavkaOr404,
                novy_stav: Annotated[str, Form()] = "",
                stav: Annotated[str, Form()] = "", hledat: Annotated[str, Form()] = ""):
    if not repo.zmen_stav(db, objednavka["id"], novy_stav):
        return _stranka(request, db, stav=stav, hledat=hledat, vybrana_id=objednavka["id"], status=409,
                        chyba="Tento přechod stavu není povolený.")
    return presmeruj("/admin/objednavky", stav=stav, hledat=hledat, id=objednavka["id"], hlaska="stav")
