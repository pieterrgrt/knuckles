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
-- Tijdelijke cache voor externe bronnen (metadata, songteksten, vertalingen). Songteksten staan alleen hier,
-- met een vervaldatum; ze worden nergens anders bewaard of doorgegeven.
CREATE TABLE IF NOT EXISTS cache (
    sleutel  TEXT PRIMARY KEY,
    waarde   TEXT NOT NULL,
    verloopt INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS llm_gebruik (
    t        INTEGER NOT NULL,
    doel     TEXT NOT NULL,
    model    TEXT NOT NULL,
    tin      INTEGER NOT NULL,
    tuit     INTEGER NOT NULL,
    kosten   REAL NOT NULL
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


def cache_lees(con: sqlite3.Connection, sleutel: str):
    import time

    rij = con.execute("SELECT waarde, verloopt FROM cache WHERE sleutel=?", (sleutel,)).fetchone()
    if not rij or rij[1] < time.time():
        return None
    return json.loads(rij[0])


def cache_zet(con: sqlite3.Connection, sleutel: str, waarde, dagen: float) -> None:
    import time

    con.execute(
        "INSERT OR REPLACE INTO cache (sleutel, waarde, verloopt) VALUES (?, ?, ?)",
        (sleutel, json.dumps(waarde, ensure_ascii=False), int(time.time() + dagen * 86400)),
    )


def cache_opruimen(con: sqlite3.Connection) -> int:
    import time

    return con.execute("DELETE FROM cache WHERE verloopt < ?", (int(time.time()),)).rowcount
