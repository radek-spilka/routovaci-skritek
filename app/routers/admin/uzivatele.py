"""Administrace uživatelů a rolí."""
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse

from app.dependencies import Admin, Db, UzivatelOr404, require_role
from app.repositories import role, uzivatele
from app.routers.admin._spolecne import presmeruj
from app.templating import templates

router = APIRouter(dependencies=[Depends(require_role("admin"))])   # uživatele a role spravuje jen admin


def _stranka(request: Request, db: Db, *, hledat: str = "", role_kod: str = "", vybrany_id: Optional[int] = None,
             hlaska: str | None = None, chyba: str | None = None, status: int = 200):
    vybrany = uzivatele.podle_id(db, vybrany_id) if vybrany_id else None
    if vybrany:
        vybrany = {**vybrany, "role": [x["kod"] for x in role.aktualni(db, vybrany["id"])]}
    return templates.TemplateResponse(request, "admin/uzivatele.html", {
        "aktivni": "uzivatele",
        "filtr": {"hledat": hledat, "role": role_kod},
        "uzivatele": uzivatele.admin_seznam(db, hledat.strip(), role_kod),
        "role": role.vsechny(db),
        "vybrany": vybrany,
        "historie": role.historie(db, vybrany["id"]) if vybrany else [],
        "hlaska": hlaska,
        "chyba": chyba,
    }, status_code=status)


@router.get("/uzivatele", response_class=HTMLResponse, summary="Uživatelé a role")
def stranka(request: Request, db: Db, hledat: str = "", role_kod: Annotated[str, Query(alias="role")] = "",
            id: Optional[int] = None, hlaska: Optional[str] = None):
    return _stranka(request, db, hledat=hledat, role_kod=role_kod, vybrany_id=id,
                    hlaska="Role uloženy – platí okamžitě, i se stávajícím přihlášením." if hlaska == "role" else None)


@router.post("/uzivatele/{uzivatel_id}/role", response_class=HTMLResponse, summary="Změna rolí")
def zmenit_role(request: Request, db: Db, admin: Admin, uzivatel: UzivatelOr404,
                role_kody: Annotated[list[str], Form(alias="role")] = [],
                hledat: Annotated[str, Form()] = "", filtr_role: Annotated[str, Form()] = ""):
    def chyba(text: str, status: int):
        return _stranka(request, db, hledat=hledat, role_kod=filtr_role, vybrany_id=uzivatel["id"],
                        chyba=text, status=status)

    nove = set(role_kody)
    if not nove:
        return chyba("Uživatel musí mít aspoň jednu roli.", 422)
    if not nove <= {r["kod"] for r in role.vsechny(db)}:
        return chyba("Vyberte role ze seznamu.", 422)
    if uzivatel["id"] == admin["id"] and "admin" not in nove:
        return chyba("Vlastní roli administrátora odebrat nemůžete.", 403)   # v systému zůstane aspoň jeden admin
    if nove == {x["kod"] for x in role.aktualni(db, uzivatel["id"])}:
        return chyba("Role se nezměnily.", 409)
    role.nastav(db, uzivatel["id"], nove)
    return presmeruj("/admin/uzivatele", hledat=hledat, role=filtr_role, id=uzivatel["id"], hlaska="role")
