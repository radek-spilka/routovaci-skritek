"""Vstupní bod aplikace: vytvoří FastAPI aplikaci a zapojí routery."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import connect, init_db
from app.dependencies import get_optional_user, nacti_hlavicku
from app.routers import admin, auth, katalog, kosik, objednavky, stranky
from app.templating import STATIC_DIR, templates


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Routovací Skřítek",
    description="E-shop se síťovým hardwarem – semestrální projekt z předmětu Webové aplikace.",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(stranky.router)
app.include_router(katalog.router)
app.include_router(auth.router)
app.include_router(kosik.router)
app.include_router(kosik.api)
app.include_router(objednavky.router)
app.include_router(admin.router)

_CHYBY = {
    403: ("Nemáte oprávnění", "Tato stránka je určena jiné roli uživatele."),
    404: ("Stránka nenalezena", "Hledaná stránka nebo produkt neexistuje, případně už se neprodává."),
    405: ("Akci nelze provést", "Tuto akci nejde spustit otevřením adresy, použijte tlačítko na stránce."),
    422: ("Neplatný požadavek", "Adresa nebo odeslaná data obsahují neplatnou hodnotu."),
}


def _chybova_stranka(request: Request, kod: int):
    _dopln_hlavicku(request)
    titulek, zprava = _CHYBY[kod]
    return templates.TemplateResponse(request, "chyba.html", {
        "kod": kod, "titulek": titulek, "zprava": zprava,
    }, status_code=kod)


def _dopln_hlavicku(request: Request) -> None:
    if hasattr(request.state, "user"):
        return
    db = connect()
    try:
        user = get_optional_user(db, request.cookies.get("access_token"))
        nacti_hlavicku(request, db, user)
    finally:
        db.close()


@app.exception_handler(StarletteHTTPException)
async def chyba_http(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api"):
        return await http_exception_handler(request, exc)
    # API dostane chybu jako JSON, člověk v prohlížeči stránku
    if exc.status_code == 401:
        return RedirectResponse("/login?nutne=1", status_code=303)
    if exc.status_code not in _CHYBY:
        return await http_exception_handler(request, exc)
    return _chybova_stranka(request, exc.status_code)


@app.exception_handler(RequestValidationError)
async def chyba_validace(request: Request, exc: RequestValidationError):
    if request.url.path.startswith("/api"):
        return await request_validation_exception_handler(request, exc)
    return _chybova_stranka(request, 422)
