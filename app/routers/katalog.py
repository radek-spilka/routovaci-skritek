"""JSON API katalogu. Volá ho JavaScript na stránce katalogu (fetch)."""
from typing import Annotated

from fastapi import APIRouter, Query

from app.dependencies import Db
from app.repositories import produkty
from app.schemas import FiltrProduktu, VysledekFiltru
from app.templating import produkt_vypis

router = APIRouter(prefix="/api", tags=["Katalog (API)"])


@router.get("/produkty", response_model=VysledekFiltru, summary="Filtrování katalogu")
def filtrovat_produkty(db: Db, filtr: Annotated[FiltrProduktu, Query()]):
    vysledek = [produkt_vypis(p) for p in produkty.filtruj(db, filtr)]
    return {"pocet": len(vysledek), "produkty": vysledek}
