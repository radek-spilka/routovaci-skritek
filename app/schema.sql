-- Routovací Skřítek – databázové schéma (SQLite, 14 tabulek podle ERD)

-- Uživatelé a role
CREATE TABLE IF NOT EXISTS uzivatelske_role (
    id      INTEGER PRIMARY KEY,
    kod     TEXT NOT NULL UNIQUE,
    nazev   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS uzivatele (
    id          INTEGER PRIMARY KEY,
    email       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    jmeno       TEXT NOT NULL,
    telefon     TEXT,
    ico         TEXT,
    heslo_hash  TEXT NOT NULL,
    ulice       TEXT,
    mesto       TEXT,
    psc         TEXT,
    vytvoreno   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS role_uzivatele (
    id           INTEGER PRIMARY KEY,
    uzivatel_id  INTEGER NOT NULL REFERENCES uzivatele(id) ON DELETE CASCADE,
    role_id      INTEGER NOT NULL REFERENCES uzivatelske_role(id),
    platne_od    TEXT NOT NULL,
    platne_do    TEXT,
    CHECK (platne_do IS NULL OR platne_do > platne_od)
);
-- uživatel může mít víc rolí najednou, ale každou nejvýš jednou platnou (platne_do IS NULL)
DROP INDEX IF EXISTS ux_jedna_platna_role;
CREATE UNIQUE INDEX IF NOT EXISTS ux_platna_role
    ON role_uzivatele(uzivatel_id, role_id) WHERE platne_do IS NULL;

-- číselník rolí: doplní chybějící role i do už existující databáze
INSERT OR IGNORE INTO uzivatelske_role (kod, nazev) VALUES
    ('zakaznik', 'Zákazník'), ('spravce', 'Správce'), ('admin', 'Administrátor');

-- Katalog
CREATE TABLE IF NOT EXISTS kategorie (
    id     INTEGER PRIMARY KEY,
    nazev  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS vyrobci (
    id     INTEGER PRIMARY KEY,
    nazev  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS produkty (
    id              INTEGER PRIMARY KEY,
    sku             TEXT NOT NULL UNIQUE,
    nazev           TEXT NOT NULL,
    popis           TEXT NOT NULL DEFAULT '',
    cena            INTEGER NOT NULL CHECK (cena >= 0),
    kategorie_id    INTEGER NOT NULL REFERENCES kategorie(id) ON DELETE RESTRICT,
    vyrobce_id      INTEGER NOT NULL REFERENCES vyrobci(id) ON DELETE RESTRICT,
    porty_rj45      INTEGER NOT NULL DEFAULT 0 CHECK (porty_rj45 >= 0),
    rychlost_portu  INTEGER CHECK (rychlost_portu IS NULL OR rychlost_portu > 0),
    poe_typ         TEXT NOT NULL DEFAULT 'zadne' CHECK (poe_typ IN ('zadne', 'poe', 'poe_plus')),
    poe_budget_w    INTEGER CHECK (poe_budget_w IS NULL OR poe_budget_w > 0),
    sfp_sloty       INTEGER NOT NULL DEFAULT 0 CHECK (sfp_sloty >= 0),
    sfp_plus_sloty  INTEGER NOT NULL DEFAULT 0 CHECK (sfp_plus_sloty >= 0),
    l3              INTEGER NOT NULL DEFAULT 0 CHECK (l3 IN (0, 1)),
    skladem_ks      INTEGER NOT NULL DEFAULT 0 CHECK (skladem_ks >= 0),
    min_zasoba      INTEGER NOT NULL DEFAULT 0 CHECK (min_zasoba >= 0),
    aktivni         INTEGER NOT NULL DEFAULT 1 CHECK (aktivni IN (0, 1)),
    CHECK (poe_typ <> 'zadne' OR poe_budget_w IS NULL)
);
CREATE INDEX IF NOT EXISTS ix_produkty_kategorie ON produkty(kategorie_id);
CREATE INDEX IF NOT EXISTS ix_produkty_vyrobce ON produkty(vyrobce_id);

CREATE TABLE IF NOT EXISTS routovaci_protokoly (
    id     INTEGER PRIMARY KEY,
    nazev  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS produkt_protokoly (
    produkt_id   INTEGER NOT NULL REFERENCES produkty(id) ON DELETE CASCADE,
    protokol_id  INTEGER NOT NULL REFERENCES routovaci_protokoly(id),
    PRIMARY KEY (produkt_id, protokol_id)
);

-- dvojice se ukládá jen jednou, menší id v produkt_id
CREATE TABLE IF NOT EXISTS kompatibilita (
    id               INTEGER PRIMARY KEY,
    produkt_id       INTEGER NOT NULL REFERENCES produkty(id) ON DELETE CASCADE,
    kompatibilni_id  INTEGER NOT NULL REFERENCES produkty(id) ON DELETE CASCADE,
    poznamka         TEXT,
    UNIQUE (produkt_id, kompatibilni_id),
    CHECK (produkt_id < kompatibilni_id)
);
CREATE INDEX IF NOT EXISTS ix_kompatibilita_druhy ON kompatibilita(kompatibilni_id);

-- Nákup
CREATE TABLE IF NOT EXISTS polozky_kosiku (
    id           INTEGER PRIMARY KEY,
    uzivatel_id  INTEGER NOT NULL REFERENCES uzivatele(id) ON DELETE CASCADE,
    produkt_id   INTEGER NOT NULL REFERENCES produkty(id),
    mnozstvi     INTEGER NOT NULL CHECK (mnozstvi > 0),
    UNIQUE (uzivatel_id, produkt_id)
);

CREATE TABLE IF NOT EXISTS objednavky (
    id            INTEGER PRIMARY KEY,
    uzivatel_id   INTEGER NOT NULL REFERENCES uzivatele(id),
    vytvoreno     TEXT NOT NULL,
    stav          TEXT NOT NULL DEFAULT 'nova'
                  CHECK (stav IN ('nova', 'zaplacena', 'odeslana', 'dorucena', 'zrusena')),
    jmeno         TEXT NOT NULL,
    telefon       TEXT NOT NULL,
    ico           TEXT,
    ulice         TEXT NOT NULL,
    mesto         TEXT NOT NULL,
    psc           TEXT NOT NULL,
    celkova_cena  INTEGER NOT NULL CHECK (celkova_cena >= 0)
);
CREATE INDEX IF NOT EXISTS ix_objednavky_uzivatel ON objednavky(uzivatel_id);

CREATE TABLE IF NOT EXISTS polozky_objednavky (
    id             INTEGER PRIMARY KEY,
    objednavka_id  INTEGER NOT NULL REFERENCES objednavky(id) ON DELETE CASCADE,
    produkt_id     INTEGER NOT NULL REFERENCES produkty(id),
    mnozstvi       INTEGER NOT NULL CHECK (mnozstvi > 0),
    cena_za_kus    INTEGER NOT NULL CHECK (cena_za_kus >= 0)
);

-- Sklad
CREATE TABLE IF NOT EXISTS pohyby_skladu (
    id             INTEGER PRIMARY KEY,
    produkt_id     INTEGER NOT NULL REFERENCES produkty(id),
    objednavka_id  INTEGER REFERENCES objednavky(id),
    typ            TEXT NOT NULL CHECK (typ IN ('naskladneni', 'prodej', 'storno', 'korekce')),
    zmena_ks       INTEGER NOT NULL CHECK (zmena_ks <> 0),
    vytvoreno      TEXT NOT NULL,
    poznamka       TEXT
);
CREATE INDEX IF NOT EXISTS ix_pohyby_produkt ON pohyby_skladu(produkt_id);

-- Web
CREATE TABLE IF NOT EXISTS sluzby (
    id      INTEGER PRIMARY KEY,
    nazev   TEXT NOT NULL,
    popis   TEXT NOT NULL,
    poradi  INTEGER NOT NULL DEFAULT 0
);
