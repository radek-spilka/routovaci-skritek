"""Spojení s databází SQLite a vytvoření tabulek."""
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterator

APP_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DB_PATH", APP_DIR.parent / "routovaci_skritek.db"))
SCHEMA_PATH = APP_DIR / "schema.sql"


def ted() -> str:
    return datetime.now().isoformat(sep=" ", timespec="seconds")


def dict_factory(cursor: sqlite3.Cursor, row: tuple) -> dict:
    nazvy = [col[0] for col in cursor.description]
    return dict(zip(nazvy, row))


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = dict_factory
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn            # tady proběhne endpoint
        conn.commit()         # vše v pořádku → uložit
    except Exception:
        conn.rollback()       # chyba → nic se neuloží
        raise
    finally:
        conn.close()


def init_db() -> None:
    conn = connect()
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        prazdna = conn.execute("SELECT COUNT(*) AS n FROM uzivatele").fetchone()["n"] == 0
        if prazdna:
            from app.seed import nahraj_ukazkova_data
            nahraj_ukazkova_data(conn)
        conn.commit()
    finally:
        conn.close()
