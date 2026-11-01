"""SQLite (stdlib). Eén tabel voor gesynchroniseerde voortgang: sleutel → JSON-waarde + tijdstempel (ms).
De app werkt offline met localStorage; bij verbinding wint per sleutel de nieuwste waarde."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS voortgang (
    gebruiker TEXT NOT NULL,
    sleutel   TEXT NOT NULL,
    waarde    TEXT NOT NULL,
    t         INTEGER NOT NULL,
    PRIMARY KEY (gebruiker, sleutel)
);
"""


def pad(data_dir: Path) -> Path:
    return data_dir / "knuckles.db"


@contextmanager
def verbind(data_dir: Path):
    data_dir.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(pad(data_dir), timeout=10)
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(SCHEMA)
        yield con
        con.commit()
    finally:
        con.close()


def alles(con: sqlite3.Connection, gebruiker: str) -> dict:
    rows = con.execute("SELECT sleutel, waarde, t FROM voortgang WHERE gebruiker=?", (gebruiker,))
    return {k: {"v": json.loads(v), "t": t} for k, v, t in rows}


def samenvoegen(con: sqlite3.Connection, gebruiker: str, items: dict) -> dict:
    """Per sleutel wint de hoogste t. Geeft de volledige stand na samenvoegen terug."""
    for k, item in items.items():
        if not isinstance(item, dict) or "t" not in item or len(k) > 200:
            continue
        con.execute(
            """INSERT INTO voortgang (gebruiker, sleutel, waarde, t) VALUES (?, ?, ?, ?)
               ON CONFLICT(gebruiker, sleutel) DO UPDATE SET waarde=excluded.waarde, t=excluded.t
               WHERE excluded.t > voortgang.t""",
            (gebruiker, k, json.dumps(item.get("v"), ensure_ascii=False), int(item["t"])),
        )
    return alles(con, gebruiker)
