"""Administrace skladu: přehled, ruční pohyb a historie."""
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse

from app import validace
from app.dependencies import Db, ProduktOr404
from app.repositories import produkty, sklad
from app.routers.admin._spolecne import ano, presmeruj
from app.templating import templates

router = APIRouter()


def _stranka(request: Request, db: Db, *, hledat: str = "", pod_minimem: bool = False,
             produkt_id: Optional[int] = None, hlaska: str | None = None,
             hodnoty: dict | None = None, chyby: dict | None = None, status: int = 200):
    vybrany = produkty.podle_id(db, produkt_id) if produkt_id else None
    return templates.TemplateResponse(request, "admin/sklad.html", {
        "aktivni": "sklad",
        "filtr": {"hledat": hledat, "pod_minimem": pod_minimem},
        "zasoby": sklad.prehled(db, hledat.strip(), pod_minimem),
        "vybrany": vybrany,
        "historie": sklad.historie(db, vybrany["id"]) if vybrany else [],
        "hodnoty": hodnoty or {"typ": "naskladneni"},
        "chyby": chyby or {},
        "hlaska": hlaska,
    }, status_code=status)


@router.get("/sklad", response_class=HTMLResponse, summary="Sklad")
def stranka(request: Request, db: Db, hledat: str = "", pod_minimem: str = "",
            produkt: Optional[int] = None, hlaska: Optional[str] = None):
    return _stranka(request, db, hledat=hledat, pod_minimem=ano(pod_minimem), produkt_id=produkt,
                    hlaska="Pohyb uložen – stav skladu se změnil." if hlaska == "pohyb" else None)


@router.post("/sklad/{produkt_id}/pohyb", response_class=HTMLResponse, summary="Skladový pohyb")
def pohyb(request: Request, db: Db, produkt: ProduktOr404,
          typ: Annotated[Literal["naskladneni", "korekce"], Form()],
          pocet: Annotated[str, Form()] = "",
          poznamka: Annotated[str, Form()] = "",
          hledat: Annotated[str, Form()] = "", pod_minimem: Annotated[str, Form()] = ""):
    pod_minimem = ano(pod_minimem)
    zpet = {"hledat": hledat, "pod_minimem": pod_minimem, "produkt_id": produkt["id"]}
    hodnoty = {"typ": typ, "pocet": pocet, "poznamka": poznamka}
    zmena, chyby = validace.pohyb(typ, pocet.strip())
    if chyby:
        return _stranka(request, db, **zpet, hodnoty=hodnoty, chyby=chyby, status=422)
    if not sklad.zapis_pohyb(db, produkt["id"], typ, zmena, poznamka.strip()[:200] or None):
        return _stranka(request, db, **zpet, hodnoty=hodnoty, status=409, chyby={
            "pocet": f"Sklad nesmí klesnout pod nulu (skladem je {produkt['skladem_ks']} ks)."})
    return presmeruj("/admin/sklad", hledat=hledat, pod_minimem=pod_minimem, produkt=produkt["id"], hlaska="pohyb")
