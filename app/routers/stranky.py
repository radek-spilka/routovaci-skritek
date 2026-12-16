"""HTML stránky veřejné části webu."""
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from pydantic import ValidationError

from app.dependencies import AktivniProduktOr404, Db, nacti_hlavicku
from app.repositories import ciselniky, kompatibilita, produkty, sluzby
from app.schemas import FiltrProduktu
from app.templating import produkt_vypis, templates

router = APIRouter(tags=["Stránky"], dependencies=[Depends(nacti_hlavicku)])

_SEZNAMY = ("kategorie", "vyrobce", "protokol")


def filtr_z_url(request: Request) -> tuple[FiltrProduktu, bool]:
    q = request.query_params
    data = {k: (q.getlist(k) if k in _SEZNAMY else q[k]) for k in q.keys()}
    try:
        return FiltrProduktu.model_validate(data), True
    except ValidationError:
        return FiltrProduktu(), False


@router.get("/", response_class=HTMLResponse, summary="Úvodní stránka")
def uvod(request: Request, db: Db):
    return templates.TemplateResponse(request, "uvod.html", {
        "kategorie": ciselniky.kategorie_s_poctem(db),
        "sluzby": sluzby.vsechny(db, limit=3),
    })


@router.get("/sluzby", response_class=HTMLResponse, summary="IT služby")
def stranka_sluzby(request: Request, db: Db):
    return templates.TemplateResponse(request, "sluzby.html", {
        "aktivni": "sluzby", "sluzby": sluzby.vsechny(db),
    })


@router.get("/katalog", response_class=HTMLResponse, summary="Katalog s filtry")
def stranka_katalog(request: Request, db: Db):
    filtr, platny = filtr_z_url(request)
    kategorie = ciselniky.kategorie_s_poctem(db)
    vybrana = [k for k in kategorie if k["id"] in filtr.kategorie]
    return templates.TemplateResponse(request, "katalog.html", {
        "aktivni": "katalog",
        "filtr": filtr,
        "filtr_platny": platny,
        "kategorie": kategorie,
        "vybrana_kategorie": vybrana[0] if len(vybrana) == 1 else None,
        "vyrobci": ciselniky.vyrobci(db),
        "protokoly": ciselniky.protokoly(db),
        "produkty": [produkt_vypis(p) for p in produkty.filtruj(db, filtr)],
    })


@router.get("/produkt/{sku}", response_class=HTMLResponse, summary="Detail produktu")
def detail_produktu(request: Request, db: Db, produkt: AktivniProduktOr404):
    return templates.TemplateResponse(request, "produkt.html", {
        "aktivni": "katalog",
        "p": produkt,
        "kompatibilni": kompatibilita.pro_produkt(db, produkt["id"]),
    })
