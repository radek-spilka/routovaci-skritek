"""Uživatelé: registrace, přihlášení, odhlášení, profil a změna hesla"""
import sqlite3
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app import validace
from app.dependencies import CurrentUser, Db, MaybeUser, Zakaznik, nacti_hlavicku
from app.repositories import role, uzivatele
from app.security import PLATNOST_TOKENU, hash_hesla, over_heslo, vytvor_token
from app.templating import templates

router = APIRouter(tags=["Uživatelé"], dependencies=[Depends(nacti_hlavicku)])

_FALESNY_HASH = hash_hesla("neexistujici-ucet")

_HLASKY = {
    "registrace": "Registrace proběhla – nyní se přihlaste.",
    "ulozeno": "Změny byly uloženy.",
    "heslo": "Heslo bylo změněno.",
}


def cil_po_prihlaseni(role_uzivatele: list[str]) -> str:
    return "/admin/produkty" if {"spravce", "admin"} & set(role_uzivatele) else "/katalog"


def presmeruj(url: str) -> RedirectResponse:
    # 303 po POST: prohlížeč načte stránku přes GET, obnovení formulář neodešle znovu
    return RedirectResponse(url, status_code=303)


@router.get("/login", response_class=HTMLResponse, summary="Přihlášení")
def login_stranka(request: Request, user: MaybeUser,
                  hlaska: Optional[str] = None, nutne: bool = False):
    if user:
        return presmeruj(cil_po_prihlaseni(user["role"]))
    return templates.TemplateResponse(request, "login.html", {
        "email": "", "chyba": None,
        "hlaska": _HLASKY.get(hlaska),
        "nutne": nutne,
    })


@router.post("/login", response_class=HTMLResponse, summary="Odeslání přihlášení")
def login_odeslani(request: Request, db: Db,
                   email: Annotated[str, Form()] = "", heslo: Annotated[str, Form()] = ""):
    if not email.strip() or not heslo:
        return templates.TemplateResponse(request, "login.html", {
            "email": email, "chyba": "Vyplňte e-mail i heslo.", "hlaska": None, "nutne": False,
        }, status_code=422)
    u = uzivatele.podle_emailu_s_heslem(db, validace.normalizuj_email(email))
    heslo_ok = over_heslo(heslo, u["heslo_hash"] if u else _FALESNY_HASH)
    if u is None or not heslo_ok:
        return templates.TemplateResponse(request, "login.html", {
            # stejná hláška pro neznámý e-mail i špatné heslo
            "email": email, "chyba": "Nesprávný e-mail nebo heslo.", "hlaska": None, "nutne": False,
        }, status_code=401)

    odpoved = presmeruj(cil_po_prihlaseni([x["kod"] for x in role.aktualni(db, u["id"])]))
    odpoved.set_cookie(
        "access_token", vytvor_token(u["id"]),
        max_age=int(PLATNOST_TOKENU.total_seconds()),
        httponly=True,       # JavaScript cookie nepřečte
        samesite="lax",      # cizí web nepošle formulář s naší cookie
    )
    return odpoved


@router.post("/logout", summary="Odhlášení")
def logout():
    odpoved = presmeruj("/")
    odpoved.delete_cookie("access_token", httponly=True, samesite="lax")
    return odpoved


@router.get("/registrace", response_class=HTMLResponse, summary="Registrace")
def registrace_stranka(request: Request, user: MaybeUser):
    if user:
        return presmeruj(cil_po_prihlaseni(user["role"]))
    return templates.TemplateResponse(request, "registrace.html", {"hodnoty": {}, "chyby": {}})


@router.post("/registrace", response_class=HTMLResponse, summary="Vytvoření účtu")
def registrace_odeslani(request: Request, db: Db,
                        email: Annotated[str, Form()] = "",
                        jmeno: Annotated[str, Form()] = "",
                        heslo: Annotated[str, Form()] = "",
                        heslo_znovu: Annotated[str, Form()] = ""):
    data, chyby = validace.registrace(email, jmeno, heslo, heslo_znovu)

    def znovu(status: int):
        return templates.TemplateResponse(request, "registrace.html",
                                          {"hodnoty": data, "chyby": chyby}, status_code=status)

    if chyby:
        return znovu(422)
    if uzivatele.email_existuje(db, data["email"]):
        chyby["email"] = "Účet s tímto e-mailem už existuje."
        return znovu(409)
    try:
        uzivatel_id = uzivatele.vytvor(db, data["email"], data["jmeno"], hash_hesla(heslo))
    except sqlite3.IntegrityError:
        chyby["email"] = "Účet s tímto e-mailem už existuje."
        return znovu(409)
    role.prirad(db, uzivatel_id, "zakaznik")    # roli si uživatel nevybírá
    return presmeruj("/login?hlaska=registrace")


def _profil(request: Request, user: dict, *, hodnoty=None, chyby=None, chyby_heslo=None,
            hlaska=None, hlaska_heslo=None, status: int = 200):
    return templates.TemplateResponse(request, "profil.html", {
        "hodnoty": hodnoty if hodnoty is not None else user,
        "chyby": chyby or {},
        "chyby_heslo": chyby_heslo or {},
        "hlaska": hlaska,
        "hlaska_heslo": hlaska_heslo,
    }, status_code=status)


@router.get("/profil", response_class=HTMLResponse, summary="Můj profil")
def profil_stranka(request: Request, user: CurrentUser, hlaska: Optional[str] = None):
    return _profil(request, user,
                   hlaska=_HLASKY["ulozeno"] if hlaska == "ulozeno" else None,
                   hlaska_heslo=_HLASKY["heslo"] if hlaska == "heslo" else None)


@router.post("/profil", response_class=HTMLResponse, summary="Uložení profilu zákazníka")
def profil_ulozit(request: Request, db: Db, user: Zakaznik,
                  jmeno: Annotated[str, Form()] = "",
                  telefon: Annotated[str, Form()] = "",
                  ico: Annotated[str, Form()] = "",
                  ulice: Annotated[str, Form()] = "",
                  mesto: Annotated[str, Form()] = "",
                  psc: Annotated[str, Form()] = ""):
    data, chyby = validace.profil(jmeno, telefon, ico, ulice, mesto, psc)
    if chyby:
        napsane = {"email": user["email"], "jmeno": jmeno, "telefon": telefon,
                   "ico": ico, "ulice": ulice, "mesto": mesto, "psc": psc}
        return _profil(request, user, hodnoty=napsane, chyby=chyby, status=422)
    uzivatele.uloz_profil(db, user["id"], data)
    return presmeruj("/profil?hlaska=ulozeno")


@router.post("/profil/heslo", response_class=HTMLResponse, summary="Změna hesla (zákazník i admin)")
def zmena_hesla(request: Request, db: Db, user: CurrentUser,
                soucasne: Annotated[str, Form()] = "",
                nove: Annotated[str, Form()] = "",
                nove_znovu: Annotated[str, Form()] = ""):
    chyby = validace.zmena_hesla(soucasne, nove, nove_znovu)
    if "soucasne" not in chyby and not over_heslo(soucasne, uzivatele.heslo_hash(db, user["id"])):
        chyby["soucasne"] = "Současné heslo není správné."
    if chyby:
        return _profil(request, user, chyby_heslo=chyby, status=422)
    uzivatele.zmen_heslo(db, user["id"], hash_hesla(nove))
    return presmeruj("/profil?hlaska=heslo")
