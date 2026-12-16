"""Sdílené závislosti (Depends) pro routery."""
import sqlite3
from typing import Annotated, Optional

from fastapi import Cookie, Depends, HTTPException, Request
from starlette.datastructures import FormData
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database import get_db
from app.repositories import kosik, objednavky, produkty, role, sluzby, uzivatele
from app.security import over_token

Db = Annotated[sqlite3.Connection, Depends(get_db)]

bearer = HTTPBearer(auto_error=False)


def get_token(
    zahlavi: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer)],
    access_token: Annotated[Optional[str], Cookie()] = None,
) -> Optional[str]:
    return zahlavi.credentials if zahlavi else access_token   # hlavička Authorization, jinak cookie


def get_optional_user(db: Db, token: Annotated[Optional[str], Depends(get_token)]) -> Optional[dict]:
    if token is None:
        return None
    uzivatel_id = over_token(token)
    if uzivatel_id is None:
        return None
    u = uzivatele.podle_id(db, uzivatel_id)
    if u is None:
        return None
    r = role.aktualni(db, uzivatel_id)       # role z databáze při každém požadavku → změna platí hned
    return {**u, "role": [x["kod"] for x in r], "role_nazvy": [x["nazev"] for x in r]}


MaybeUser = Annotated[Optional[dict], Depends(get_optional_user)]


def get_current_user(user: MaybeUser) -> dict:
    if user is None:
        raise HTTPException(status_code=401, detail="Nejste přihlášen",   # nepřihlášený
                            headers={"WWW-Authenticate": "Bearer"})
    return user


CurrentUser = Annotated[dict, Depends(get_current_user)]


def require_role(*povolene: str):
    def kontrola(user: CurrentUser) -> dict:
        if not set(user["role"]) & set(povolene):      # stačí mít aspoň jednu z povolených rolí
            raise HTTPException(status_code=403, detail="Nemáte oprávnění")
        return user
    return kontrola


Zakaznik = Annotated[dict, Depends(require_role("zakaznik"))]
Spravce = Annotated[dict, Depends(require_role("spravce", "admin"))]   # správu e-shopu smí správce i admin
Admin = Annotated[dict, Depends(require_role("admin"))]


def nacti_hlavicku(request: Request, db: Db, user: MaybeUser) -> None:
    # údaje pro hlavičku stránky; do šablon je předá templating.prihlaseny_uzivatel
    request.state.user = user
    request.state.pocet_v_kosiku = (
        kosik.pocet_kusu(db, user["id"]) if user and "zakaznik" in user["role"] else 0
    )


def get_aktivni_produkt_or_404(sku: str, db: Db) -> dict:
    p = produkty.podle_sku(db, sku)
    if p is None or not p["aktivni"]:
        raise HTTPException(status_code=404, detail="Produkt nenalezen")
    return p


AktivniProduktOr404 = Annotated[dict, Depends(get_aktivni_produkt_or_404)]


async def data_formulare(request: Request) -> FormData:
    return await request.form()


Formular = Annotated[FormData, Depends(data_formulare)]


def get_produkt_or_404(produkt_id: int, db: Db) -> dict:
    p = produkty.podle_id(db, produkt_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Produkt nenalezen")
    return p


def get_objednavka_or_404(objednavka_id: int, db: Db) -> dict:
    o = objednavky.detail(db, objednavka_id)
    if o is None:
        raise HTTPException(status_code=404, detail="Objednávka nenalezena")
    return o


def get_uzivatel_or_404(uzivatel_id: int, db: Db) -> dict:
    u = uzivatele.podle_id(db, uzivatel_id)
    if u is None:
        raise HTTPException(status_code=404, detail="Uživatel nenalezen")
    return u


def get_sluzba_or_404(sluzba_id: int, db: Db) -> dict:
    s = sluzby.podle_id(db, sluzba_id)
    if s is None:
        raise HTTPException(status_code=404, detail="Služba nenalezena")
    return s


ProduktOr404 = Annotated[dict, Depends(get_produkt_or_404)]
ObjednavkaOr404 = Annotated[dict, Depends(get_objednavka_or_404)]
UzivatelOr404 = Annotated[dict, Depends(get_uzivatel_or_404)]
SluzbaOr404 = Annotated[dict, Depends(get_sluzba_or_404)]
