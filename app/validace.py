"""Kontrola hodnot z HTML formulářů (validace na serveru, chyba u konkrétního pole)."""
import re

from email_validator import EmailNotValidError, validate_email
from pydantic import ValidationError

MIN_HESLO, MAX_HESLO = 8, 128


def _text(hodnota: str | None) -> str:
    return " ".join((hodnota or "").split())


def _jmeno(hodnota: str, chyby: dict) -> str:
    jmeno = _text(hodnota)
    if not 2 <= len(jmeno) <= 100:
        chyby["jmeno"] = "Vyplňte jméno a příjmení (2 až 100 znaků)."
    return jmeno


def _nove_heslo(heslo: str, znovu: str, chyby: dict, pole: str, pole_znovu: str) -> None:
    if not MIN_HESLO <= len(heslo) <= MAX_HESLO:
        chyby[pole] = f"Heslo musí mít alespoň {MIN_HESLO} znaků."
    elif heslo != znovu:
        chyby[pole_znovu] = "Hesla se neshodují."


def normalizuj_email(email: str) -> str:
    try:
        return validate_email(email.strip(), check_deliverability=False).normalized
    except EmailNotValidError:
        return email.strip()


def registrace(email: str, jmeno: str, heslo: str, heslo_znovu: str) -> tuple[dict, dict]:
    chyby: dict = {}
    email = email.strip()
    try:
        email = validate_email(email, check_deliverability=False).normalized
    except EmailNotValidError:
        chyby["email"] = "Zadejte e-mail ve tvaru jmeno@domena.cz."
    data = {"email": email, "jmeno": _jmeno(jmeno, chyby)}
    _nove_heslo(heslo, heslo_znovu, chyby, "heslo", "heslo_znovu")
    return data, chyby


def profil(jmeno: str, telefon: str, ico: str, ulice: str, mesto: str, psc: str) -> tuple[dict, dict]:
    chyby: dict = {}
    data = {"jmeno": _jmeno(jmeno, chyby)}

    telefon = _text(telefon)
    cislic = len(re.sub(r"\D", "", telefon))
    if telefon and (not re.fullmatch(r"\+?[\d ]+", telefon) or not 9 <= cislic <= 15):
        chyby["telefon"] = "Zadejte telefon, např. +420 777 123 456."
    data["telefon"] = telefon or None

    ico = re.sub(r"\s", "", ico or "")
    if ico and not re.fullmatch(r"\d{8}", ico):
        chyby["ico"] = "IČO má 8 číslic."
    data["ico"] = ico or None

    for pole, hodnota in (("ulice", ulice), ("mesto", mesto)):
        hodnota = _text(hodnota)
        if len(hodnota) > 100:
            chyby[pole] = "Nejvýše 100 znaků."
        data[pole] = hodnota or None

    psc = re.sub(r"\s", "", psc or "")
    if psc and not re.fullmatch(r"\d{5}", psc):
        chyby["psc"] = "PSČ má 5 číslic."
    data["psc"] = f"{psc[:3]} {psc[3:]}" if psc and "psc" not in chyby else (psc or None)
    return data, chyby


def zmena_hesla(soucasne: str, nove: str, nove_znovu: str) -> dict:
    chyby: dict = {}
    if not soucasne:
        chyby["soucasne"] = "Zadejte současné heslo."
    _nove_heslo(nove, nove_znovu, chyby, "nove", "nove_znovu")
    return chyby


def dorucovaci_udaje(jmeno: str, telefon: str, ico: str, ulice: str, mesto: str, psc: str) -> tuple[dict, dict]:
    data, chyby = profil(jmeno, telefon, ico, ulice, mesto, psc)
    povinne = {"telefon": "Vyplňte telefon.", "ulice": "Vyplňte ulici a číslo popisné.",
               "mesto": "Vyplňte město.", "psc": "Vyplňte PSČ."}
    for pole, text in povinne.items():
        if not data[pole] and pole not in chyby:
            chyby[pole] = text
    return data, chyby


_ZPRAVY = {
    "string_too_short": "Text je příliš krátký (alespoň {min_length} znaky).",
    "string_too_long": "Text je příliš dlouhý (nejvýše {max_length} znaků).",
    "string_pattern_mismatch": "Jen písmena bez diakritiky, číslice a pomlčky.",
    "int_parsing": "Zadejte celé číslo.",
    "greater_than_equal": "Nejmenší povolená hodnota je {ge}.",
    "greater_than": "Hodnota musí být větší než {gt}.",
    "less_than_equal": "Největší povolená hodnota je {le}.",
    "literal_error": "Vyberte jednu z nabízených možností.",
}


def chyby_pydanticu(exc: ValidationError) -> dict:
    chyby: dict = {}
    for e in exc.errors():
        pole = str(e["loc"][0]) if e["loc"] else "formular"
        if e.get("input") in ("", None) and e["type"] != "literal_error":
            text = "Vyplňte toto pole."
        else:
            text = _ZPRAVY.get(e["type"], "Neplatná hodnota.").format(**e.get("ctx", {}))
        chyby.setdefault(pole, text)
    return chyby


def nazev(hodnota: str, pole: str = "nazev", max_delka: int = 100) -> tuple[str, dict]:
    text = _text(hodnota)
    if not 2 <= len(text) <= max_delka:
        return text, {pole: f"Vyplňte název (2 až {max_delka} znaků)."}
    return text, {}


def sluzba(nazev_: str, popis: str, poradi: str) -> tuple[dict, dict]:
    data = {}
    data["nazev"], chyby = nazev(nazev_, max_delka=100)
    data["popis"] = (popis or "").strip()
    if not 10 <= len(data["popis"]) <= 2000:
        chyby["popis"] = "Popis má mít 10 až 2000 znaků."
    try:
        data["poradi"] = int(poradi)
        if not 0 <= data["poradi"] <= 999:
            raise ValueError
    except ValueError:
        data["poradi"] = poradi
        chyby["poradi"] = "Zadejte celé číslo 0 až 999."
    return data, chyby


def pohyb(typ: str, pocet: str) -> tuple[int | None, dict]:
    try:
        n = int(pocet)
    except ValueError:
        return None, {"pocet": "Zadejte celé číslo."}
    if typ == "naskladneni" and n <= 0:
        return None, {"pocet": "Naskladnit lze jen kladný počet kusů."}
    if typ == "korekce" and n == 0:
        return None, {"pocet": "Korekce nesmí být nulová."}
    if abs(n) > 100_000:
        return None, {"pocet": "Příliš velké číslo."}
    return n, {}
