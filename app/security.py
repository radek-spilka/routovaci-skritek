"""Bezpečnost: hashování hesel (scrypt + sůl) a JWT tokeny (přednáška, týden 5)."""
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt

# tajný klíč patří do proměnné prostředí JWT_SECRET, výchozí hodnota je jen pro vývoj
SECRET_KEY = os.getenv("JWT_SECRET", "vyvojovy-klic-routovaci-skritek-zmenit-na-serveru")
ALGORITHM = "HS256"
PLATNOST_TOKENU = timedelta(minutes=60)

_N, _R, _P = 2**14, 8, 1


def hash_hesla(heslo: str) -> str:
    sul = os.urandom(16)                     # náhodná sůl pro každé heslo
    h = hashlib.scrypt(heslo.encode("utf-8"), salt=sul, n=_N, r=_R, p=_P)
    return sul.hex() + "$" + h.hex()


def over_heslo(heslo: str, ulozeny: str) -> bool:
    try:
        sul_hex, hash_hex = ulozeny.split("$")
    except ValueError:
        return False
    h = hashlib.scrypt(heslo.encode("utf-8"), salt=bytes.fromhex(sul_hex), n=_N, r=_R, p=_P)
    return hmac.compare_digest(h.hex(), hash_hex)   # porovnání vždy stejně dlouho


def vytvor_token(uzivatel_id: int) -> str:
    ted = datetime.now(timezone.utc)
    # v tokenu je jen id uživatele (sub), role se čte z databáze
    obsah = {"sub": str(uzivatel_id), "iat": ted, "exp": ted + PLATNOST_TOKENU}
    return jwt.encode(obsah, SECRET_KEY, algorithm=ALGORITHM)


def over_token(token: str) -> Optional[int]:
    try:
        obsah = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])   # ověří podpis i vypršení
        return int(obsah["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
