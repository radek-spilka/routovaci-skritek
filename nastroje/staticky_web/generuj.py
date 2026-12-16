"""Vygeneruje statickou ukázku webu (jen HTML, CSS, JS a JSON) pro GitHub Pages.

Spuštění z kořene projektu:
    python nastroje/staticky_web/generuj.py ..\\routovaci-skritek-static-web

Web se uloží do podsložky docs/ repozitáře (GitHub Pages: Settings → Pages → main, /docs).

Jak to funguje:
1. Spustí aplikaci na pozadí s čistou dočasnou databází (ze seed.py), tvoje databáze se nemění.
2. Stáhne z ní stránky jako nepřihlášený návštěvník: úvod, služby, katalog a detail každého produktu.
3. Upraví odkazy na .html soubory, odebere přihlášení a nákup a přidá pruh „statická ukázka“.
4. Katalog filtruje v prohlížeči nad souborem data/produkty.json místo dotazu na server.
"""
import hashlib
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

NASTROJ = Path(__file__).resolve().parent
KOREN = NASTROJ.parents[1]
GITHUB = "https://github.com/radek-spilka/routovaci-skritek"

# čistá databáze jen pro generování – musí se nastavit dřív, než se načte app.database
DOCASNA = Path(tempfile.mkdtemp()) / "staticky.db"
os.environ["DB_PATH"] = str(DOCASNA)
sys.path.insert(0, str(KOREN))

import uvicorn  # noqa: E402

from app.database import connect  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories import produkty  # noqa: E402
from app.schemas import FiltrProduktu  # noqa: E402
from app.templating import STATIC_DIR, produkt_vypis  # noqa: E402

PRUH = (
    '<p class="staticka-ukazka">Statická ukázka školního projektu · fiktivní firma, nic se neprodává · '
    f'<a href="{GITHUB}">celá aplikace na GitHubu</a></p>'
)


# --- 1. aplikace na pozadí ------------------------------------------------
def volny_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def spust_server(port: int) -> uvicorn.Server:
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    return server


# --- 2. úpravy HTML -------------------------------------------------------
def prepis_adresu(url: str) -> str:
    """Adresa aplikace → soubor statického webu (relativně, funguje na GitHub Pages i na vlastní doméně)."""
    if not url.startswith("/"):
        return url                      # #obsah, https://…, mailto:…
    cesta, _, dotaz = url.partition("?")
    if cesta.startswith("/static/"):
        nova = cesta[1:]
    elif cesta == "/":
        nova = "index.html"
    elif cesta in ("/sluzby", "/katalog"):
        nova = cesta[1:] + ".html"
    elif cesta.startswith("/produkt/"):
        nova = f"produkt-{cesta.removeprefix('/produkt/')}.html"
    else:
        raise ValueError(f"Neznámá adresa ve statickém webu: {url}")
    return nova + (f"?{dotaz}" if dotaz else "")


def uprav_html(html: str, zaklad: str) -> str:
    html = html.replace(zaklad, "")                     # url_for() dává absolutní adresy
    # přihlášení, registrace a „Přihlaste se pro nákup“ ve statickém webu nedávají smysl
    html = re.sub(r'<a\b[^>]*href="/(?:login|registrace)"[^>]*>.*?</a>', "", html, flags=re.S)
    html = re.sub(r"<p>\s*</p>", "", html)
    html = re.sub(r'\b(href|src|action)="([^"]*)"',
                  lambda m: f'{m[1]}="{prepis_adresu(m[2])}"', html)
    # pruh na začátek hlavičky (ta je sticky, takže pruh zůstává vidět), vlastní styly, GitHub v patičce
    if "<header>" not in html:
        raise RuntimeError("Ve stránce chybí <header> pro žlutý pruh")
    html = html.replace("<header>", "<header>\n  " + PRUH, 1)
    html = html.replace('<link rel="icon"', '<link rel="stylesheet" href="static/staticky.css">\n  <link rel="icon"', 1)
    html = html.replace("+420 555 123 456</p>",
                        f'+420 555 123 456 · <a href="{GITHUB}">GitHub</a></p>', 1)
    # katalog: filtrování v prohlížeči (filtr-staticky.js musí být před katalog.js)
    html = html.replace('<script src="static/js/katalog.js" defer></script>',
                        '<script src="static/js/filtr-staticky.js" defer></script>\n'
                        '<script src="static/js/katalog.js" defer></script>')
    return html


def uprav_katalog_js(js: str) -> str:
    nahrady = [
        ('history.replaceState(null, "", p.size ? `/katalog?${p}` : "/katalog");',
         'history.replaceState(null, "", p.size ? `katalog.html?${p}` : "katalog.html");'),
        ('await fetch(`/api/produkty?${p}`, { headers: { Accept: "application/json" } });',
         "await filtrujStaticky(p);   // statická verze: filtr nad data/produkty.json"),
    ]
    for stare, nove in nahrady:
        if js.count(stare) != 1:
            raise RuntimeError(f"V katalog.js chybí očekávaný řádek: {stare}")
        js = js.replace(stare, nove)
    return js


# --- 3. data katalogu -----------------------------------------------------
def data_katalogu(db) -> list[dict]:
    protokoly: dict[int, list[int]] = {}
    for r in db.execute("SELECT produkt_id, protokol_id FROM produkt_protokoly"):
        protokoly.setdefault(r["produkt_id"], []).append(r["protokol_id"])
    vysledek = []
    for p in produkty.filtruj(db, FiltrProduktu()):     # všechny aktivní produkty
        v = produkt_vypis(p)
        v["url"] = prepis_adresu(v["url"])
        v["obrazek"] = prepis_adresu(v["obrazek"])
        v.update({k: p[k] for k in ("kategorie_id", "vyrobce_id", "porty_rj45", "rychlost_portu",
                                    "poe_typ", "poe_budget_w", "sfp_sloty", "sfp_plus_sloty", "l3")})
        v["protokoly"] = protokoly.get(p["id"], [])
        vysledek.append(v)
    return vysledek


# --- 4. zápis -------------------------------------------------------------
def vycisti(slozka_webu: Path) -> None:
    """Smaže jen to, co generuje tento skript (.git, CNAME a README zůstanou)."""
    for f in slozka_webu.glob("*.html"):
        f.unlink()
    for podslozka in ("static", "data"):
        shutil.rmtree(slozka_webu / podslozka, ignore_errors=True)
    (slozka_webu / ".nojekyll").unlink(missing_ok=True)


def presun_stary_web(repozitar: Path, web: Path) -> None:
    """Starší verze generovala web přímo do kořene repozitáře – uklidit ho a CNAME přesunout do docs/."""
    vycisti(repozitar)
    if (repozitar / "CNAME").exists() and not (web / "CNAME").exists():
        shutil.move(repozitar / "CNAME", web / "CNAME")


def zkopiruj_static(vystup: Path, skus: set[str]) -> None:
    cil = vystup / "static"
    shutil.copytree(STATIC_DIR / "fonty", cil / "fonty")
    # písma mají v CSS adresu /static/fonty/…, na GitHub Pages je ale web v podsložce
    # → relativní cesta (vůči static/styl.css) funguje všude
    css = (STATIC_DIR / "styl.css").read_text(encoding="utf-8")
    (cil / "styl.css").write_text(css.replace('url("/static/', 'url("'), encoding="utf-8")
    shutil.copy2(NASTROJ / "staticky.css", cil / "staticky.css")
    (cil / "js").mkdir()
    shutil.copy2(STATIC_DIR / "js" / "hlavicka.js", cil / "js" / "hlavicka.js")
    shutil.copy2(NASTROJ / "filtr-staticky.js", cil / "js" / "filtr-staticky.js")
    katalog = (STATIC_DIR / "js" / "katalog.js").read_text(encoding="utf-8")
    (cil / "js" / "katalog.js").write_text(uprav_katalog_js(katalog), encoding="utf-8")
    # obrázky: vše kromě fotek produktů, ty jen pro produkty, které na webu jsou
    shutil.copytree(STATIC_DIR / "img", cil / "img",
                    ignore=lambda slozka, soubory: [s for s in soubory
                                                    if Path(slozka).name == "produkty" and Path(s).stem not in skus])


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Použití: python nastroje/staticky_web/generuj.py <složka repozitáře statického webu>")
    repozitar = Path(sys.argv[1]).resolve()
    if repozitar == KOREN or KOREN in repozitar.parents:
        sys.exit("Výstup musí být mimo složku projektu (např. ..\\routovaci-skritek-static-web).")
    vystup = repozitar / "docs"          # celý web v jedné složce, v kořeni zůstane jen README
    vystup.mkdir(parents=True, exist_ok=True)

    port = volny_port()
    zaklad = f"http://127.0.0.1:{port}"
    server = spust_server(port)
    try:
        db = connect()
        data = data_katalogu(db)
        db.close()

        presun_stary_web(repozitar, vystup)
        vycisti(vystup)
        stranky = {"index.html": "/", "sluzby.html": "/sluzby", "katalog.html": "/katalog"}
        stranky |= {f"produkt-{p['sku']}.html": f"/produkt/{p['sku']}" for p in data}
        for soubor, cesta in stranky.items():
            with urllib.request.urlopen(zaklad + cesta) as odpoved:
                html = odpoved.read().decode("utf-8")
            (vystup / soubor).write_text(uprav_html(html, zaklad), encoding="utf-8")

        (vystup / "data").mkdir()
        (vystup / "data" / "produkty.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        zkopiruj_static(vystup, {p["sku"] for p in data})
        # CSS a JS s otiskem obsahu (?v=…), aby prohlížeč po změně nepoužil starou verzi z mezipaměti
        def s_otiskem(m: re.Match) -> str:
            otisk = hashlib.sha1((vystup / m[2]).read_bytes()).hexdigest()[:8]
            return f'{m[1]}="{m[2]}?v={otisk}"'
        for f in vystup.glob("*.html"):
            html = f.read_text(encoding="utf-8")
            html = re.sub(r'\b(href|src)="(static/[^"?]+\.(?:css|js))"', s_otiskem, html)
            f.write_text(html, encoding="utf-8")
        # kontrola: na GitHub Pages je web v podsložce, absolutní /static/… by nefungovalo
        for f in [*vystup.glob("*.html"), *vystup.glob("static/**/*.css"), *vystup.glob("static/**/*.js")]:
            if '"/static/' in f.read_text(encoding="utf-8"):
                raise RuntimeError(f"V {f.name} zůstala absolutní adresa /static/")
        (vystup / ".nojekyll").touch()      # GitHub Pages: soubory servírovat tak, jak jsou
        readme = repozitar / "README.md"
        if not readme.exists():             # README se vytvoří jen poprvé, pak ho můžeš upravit
            shutil.copy2(NASTROJ / "README-static.md", readme)
        print(f"Hotovo: {len(stranky)} stránek, {len(data)} produktů → {vystup}")
    finally:
        server.should_exit = True
        time.sleep(0.3)
        shutil.rmtree(DOCASNA.parent, ignore_errors=True)


if __name__ == "__main__":
    main()
