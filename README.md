<div align="center">

<img src="app/static/img/logo.svg" width="110" alt="Logo Routovací Skřítek">

# Routovací Skřítek s. r. o.

Webová prezentace a e-shop fiktivní firmy se síťovým hardwarem

[![Python](https://img.shields.io/badge/Python-3.13%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Jinja2](https://img.shields.io/badge/Jinja2-3.1-B41717?logo=jinja&logoColor=white)](https://jinja.palletsprojects.com/)
[![Web](https://img.shields.io/badge/web-routovaciskritek.cz-0f766e)](https://www.routovaciskritek.cz)

</div>

Tento projekt vznikl v rámci předmětu VWA (Vývoj Webových aplikací) na Mendelově univerzitě v Brně. Cílem bylo navrhnout a realizovat funkční webovou aplikaci – prezentaci a e-shop fiktivní firmy, která prodává síťový hardware a nabízí návrh a instalaci sítí.

> **Školní projekt.** Firma, produkty i výrobci (SkřítekNet, PortLabs, VlnaNet) jsou smyšlení, nic se tu skutečně neprodává.

🌐 **Živá ukázka (statická verze):** [www.routovaciskritek.cz](https://www.routovaciskritek.cz)

## 👥 Autor
[@radek-spilka](https://github.com/radek-spilka)

## 🛒 O projektu
Routovací Skřítek je e-shop se switchi, routery, SFP moduly a příslušenstvím. Katalog klade důraz na technické parametry, takže si zákazník může vyfiltrovat třeba switch s alespoň 8 porty, PoE+ a dostatečným PoE rozpočtem pro své kamery. Vedle e-shopu web prezentuje IT služby firmy (návrh sítě, instalace, servis).

![Úvodní stránka](docs/uvod.png)

## ⚙️ Funkce podle rolí
Aplikace striktně odděluje role a každá vidí jen to, co smí.

*   **Návštěvník:** katalog s filtry podle kategorie, výrobce, ceny, počtu RJ45 portů, rychlosti portů, PoE / PoE+ a PoE rozpočtu. Řazení a stránkování běží přes JavaScript `fetch` bez načítání celé stránky. Dále detail produktu s parametry a kompatibilními produkty, přehled služeb, registrace a přihlášení.
*   **Zákazník:** košík s kontrolou dostupnosti na skladě, vytvoření objednávky, přehled a detail vlastních objednávek, zrušení objednávky, úprava profilu a změna hesla.
*   **Správce:** správa produktů (přidání, úprava, aktivace / deaktivace, kompatibilita), naskladnění a korekce zásob, objednávky všech zákazníků a změna jejich stavu, kategorie, výrobci a IT služby.
*   **Administrátor:** vše co správce a navíc správa uživatelů a jejich rolí.

## 🖼️ Ukázky
Katalog s filtry:

![Katalog s filtry](docs/katalog.png)

Administrace produktů:

![Administrace produktů](docs/admin.png)

## 🧰 Použité technologie
*   **Python + FastAPI:** server, routování a validace vstupů přes Pydantic.
*   **SQLite:** vestavěný modul `sqlite3`, SQL dotazy psané ručně.
*   **Jinja2:** šablony stránek.
*   **CSS:** vlastní, bez frameworku, písma Space Grotesk a JetBrains Mono.
*   **JavaScript:** `fetch` pro filtrování katalogu a košík.
*   **Bezpečnost:** přihlášení přes JWT token v cookie, hesla hashovaná scryptem se solí.

## 🚀 Spuštění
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

Web pak běží na <http://127.0.0.1:8000>, dokumentace API na <http://127.0.0.1:8000/docs>.

## 🔑 Demo účty
| Role | E-mail | Heslo |
|---|---|---|
| Administrátor | `admin@skritek.cz` | `Admin123!` |
| Správce | `spravce@skritek.cz` | `Spravce123!` |
| Zákazník | `jan.novak@firma.cz` | `Zakaznik123!` |

Účty jsou jen pro vyzkoušení na vlastním počítači.

## 🗄️ Databáze
Databáze `routovaci_skritek.db` není součástí repozitáře. Vytvoří se sama při prvním spuštění: struktura ze souboru `app/schema.sql` a ukázková data (produkty, služby, účty) z `app/seed.py`.

Když chceš začít znovu s čistými daty, stačí soubor `routovaci_skritek.db` smazat a aplikaci spustit znovu.

## 📁 Struktura projektu
```text
app/
├── main.py          # vytvoření aplikace a připojení routerů
├── database.py      # připojení k SQLite a založení databáze
├── schema.sql       # tabulky a vazby
├── seed.py          # ukázková data
├── security.py      # hashování hesel a JWT tokeny
├── dependencies.py  # přihlášený uživatel a kontrola rolí
├── schemas.py       # Pydantic modely pro vstupy
├── validace.py      # kontroly formulářů
├── routers/         # stránky a API (katalog, košík, objednávky, přihlášení)
│   └── admin/       # administrace (produkty, sklad, objednávky, uživatelé, služby)
├── repositories/    # SQL dotazy do databáze
├── templates/       # Jinja2 šablony stránek
└── static/          # CSS, JavaScript, obrázky a písma
```

## 🔧 Konfigurace
| Proměnná | Význam |
|---|---|
| `JWT_SECRET` | Tajný klíč pro podpis přihlašovacích tokenů. Bez nastavení se použije vývojová hodnota, na serveru ji vždy nastav. |
