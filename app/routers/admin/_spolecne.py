"""Pomocné funkce sdílené stránkami administrace."""
from fastapi.responses import RedirectResponse

from app.templating import adresa


def ano(hodnota: str) -> bool:
    return hodnota.strip().lower() in ("true", "on", "1", "ano")


def presmeruj(cesta: str, **parametry) -> RedirectResponse:
    return RedirectResponse(adresa(cesta, **parametry), status_code=303)
