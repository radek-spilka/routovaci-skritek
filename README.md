# Routovací Skřítek s. r. o.

Webová prezentace a e-shop fiktivní firmy, která prodává síťový hardware (switche, routery, SFP moduly a příslušenství) a nabízí návrh a instalaci sítí.

> **Školní projekt.** Firma, produkty i výrobci (SkřítekNet, PortLabs, VlnaNet) jsou smyšlení, nic se tu skutečně neprodává.
> Semestrální projekt do předmětu Webové aplikace, MENDELU, ZS 2026/27.

![Úvodní stránka](docs/uvod.png)

## Co aplikace umí

Aplikace rozlišuje role a každá vidí jen to, co smí.

**Návštěvník (bez přihlášení)**
- katalog s filtry podle kategorie, výrobce, ceny, počtu RJ45 portů, rychlosti portů, PoE / PoE+ a PoE rozpočtu
- řazení a stránkování výsledků (filtrování běží přes JavaScript `fetch` bez načítání celé stránky)
- detail produktu s technickými parametry a kompatibilními produkty
- přehled IT služeb, registrace a přihlášení

**Zákazník**
- košík s kontrolou dostupnosti na skladě
- vytvoření objednávky, přehled a detail vlastních objednávek, zrušení objednávky
- úprava profilu a změna hesla

**Správce**
- správa produktů: přidání, úprava, aktivace / deaktivace, kompatibilita
- sklad: naskladnění a korekce zásob, přehled skladových pohybů
- objednávky všech zákazníků a změna jejich stavu
- kategorie, výrobci a IT služby

**Administrátor**
- vše co správce a navíc správa uživatelů a jejich rolí

![Katalog s filtry](docs/katalog.png)

![Administrace produktů](docs/admin.png)

## Použité technologie

- **Python** + **FastAPI** (server, routování, validace přes Pydantic)
- **SQLite** přes vestavěný modul `sqlite3`, SQL dotazy psané ručně
- **Jinja2** šablony
- vlastní **CSS** bez frameworku, písma Space Grotesk a JetBrains Mono
- **JavaScript** (`fetch`) pro filtrování katalogu a košík
- přihlášení přes **JWT** token v cookie, hesla hashovaná **scryptem** se solí

## Spuštění

Je potřeba mít nainstalovaný Python 3.

**Windows:** stačí dvojklik na `spustit.bat`. Při prvním spuštění si sám vytvoří virtuální prostředí `.venv` a nainstaluje knihovny.

**Ručně (Windows / Linux / macOS):**

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Web pak běží na <http://127.0.0.1:8000>. Dokumentace API je na <http://127.0.0.1:8000/docs>.

## Demo účty

| Role | E-mail | Heslo |
|---|---|---|
| Administrátor | `admin@skritek.cz` | `Admin123!` |
| Správce | `spravce@skritek.cz` | `spravce` |
| Zákazník | `jan.novak@firma.cz` | `Zakaznik123!` |

Účty jsou jen pro vyzkoušení na vlastním počítači.

## Databáze

Databáze `routovaci_skritek.db` není součástí repozitáře. Vytvoří se sama při prvním spuštění: struktura ze souboru `app/schema.sql` a ukázková data (produkty, služby, účty) z `app/seed.py`.

Když chceš začít znovu s čistými daty, stačí soubor `routovaci_skritek.db` smazat a aplikaci spustit znovu.

## Struktura projektu

```
app/
├── main.py          # vytvoření aplikace a připojení routerů
├── database.py      # připojení k SQLite a založení databáze
├── schema.sql       # tabulky a vazby
├── seed.py          # ukázková data
├── security.py      # hashování hesel a JWT tokeny
├── dependencies.py  # přihlášený uživatel a kontrola rolí
├── schemas.py       # Pydantic modely pro vstupy
├── validace.py      # kontroly formulářů
├── routers/         # jednotlivé stránky a API (katalog, košík, objednávky, přihlášení)
│   └── admin/       # administrace (produkty, sklad, objednávky, uživatelé, služby)
├── repositories/    # SQL dotazy do databáze
├── templates/       # Jinja2 šablony stránek
└── static/          # CSS, JavaScript, obrázky a písma
```

## Konfigurace

| Proměnná | Význam |
|---|---|
| `JWT_SECRET` | tajný klíč pro podpis přihlašovacích tokenů. Bez nastavení se použije vývojová hodnota, na serveru ji vždy nastav. |

## Autor

Radek Spilka, Mendelova univerzita v Brně
