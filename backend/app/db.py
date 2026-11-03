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
-- Bibliotheek (fase 1). Persoonlijke data: alleen in data/, nooit in git.
CREATE TABLE IF NOT EXISTS artiest (
    id        INTEGER PRIMARY KEY,
    naam      TEXT NOT NULL,
    foto      TEXT NOT NULL DEFAULT '',
    mbid      TEXT,
    genres    TEXT NOT NULL DEFAULT '[]',
    verwant_t INTEGER
);
CREATE TABLE IF NOT EXISTS track (
    id           INTEGER PRIMARY KEY,
    isrc         TEXT,
    titel        TEXT NOT NULL,
    artiest_id   INTEGER,
    artiest      TEXT NOT NULL DEFAULT '',
    album_id     INTEGER,
    album        TEXT NOT NULL DEFAULT '',
    hoes         TEXT NOT NULL DEFAULT '',
    duur         INTEGER NOT NULL DEFAULT 0,
    jaar         INTEGER,
    rank         INTEGER,
    dz_bpm       REAL,
    gain         REAL,
    dz_genres    TEXT NOT NULL DEFAULT '[]',
    mb_genres    TEXT NOT NULL DEFAULT '[]',
    componist    TEXT,
    werk         TEXT,
    taal         TEXT,
    taal_bron    TEXT,
    taal_zeker   REAL,
    instrumentaal INTEGER NOT NULL DEFAULT 0,
    verrijkt     INTEGER NOT NULL DEFAULT 0,   -- 0 = nog doen, 1 = klaar, -1 = mislukt
    t            INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS track_artiest ON track(artiest_id);
CREATE INDEX IF NOT EXISTS track_isrc ON track(isrc);
CREATE TABLE IF NOT EXISTS analyse (
    track_id   INTEGER PRIMARY KEY,
    status     TEXT NOT NULL,
    toon       TEXT,
    modus      TEXT,
    toon_zeker REAL,
    toon_alt   TEXT,
    tempo      REAL,
    tempo_alt  REAL,
    tempo_zeker REAL,
    akkoorden  TEXT NOT NULL DEFAULT '[]',
    progressie TEXT,
    progressie_zeker REAL,
    energie    REAL,
    t          INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS lijst (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    naam      TEXT NOT NULL,
    bron      TEXT NOT NULL,
    extern_id TEXT UNIQUE
);
CREATE TABLE IF NOT EXISTS in_lijst (
    lijst_id   INTEGER NOT NULL,
    track_id   INTEGER NOT NULL,
    toegevoegd INTEGER,
    PRIMARY KEY (lijst_id, track_id)
);
CREATE INDEX IF NOT EXISTS in_lijst_track ON in_lijst(track_id);
CREATE TABLE IF NOT EXISTS luister (
    track_id INTEGER NOT NULL,
    t        INTEGER NOT NULL,
    platform TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (track_id, t)
);
CREATE TABLE IF NOT EXISTS import_rij (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    sleutel  TEXT UNIQUE NOT NULL,
    isrc     TEXT,
    titel    TEXT NOT NULL DEFAULT '',
    artiest  TEXT NOT NULL DEFAULT '',
    album    TEXT NOT NULL DEFAULT '',
    lijst_id INTEGER,
    toegevoegd INTEGER,
    momenten TEXT NOT NULL DEFAULT '[]',
    track_id INTEGER,
    status   TEXT NOT NULL DEFAULT 'open'          -- open | gekoppeld | onbekend
);
CREATE TABLE IF NOT EXISTS oordeel (
    track_id   INTEGER PRIMARY KEY,
    artiest_id INTEGER,
    soort      TEXT NOT NULL,
    t          INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS kandidaat (
    track_id INTEGER PRIMARY KEY,
    score    REAL NOT NULL,
    redenen  TEXT NOT NULL,
    t        INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS instelling (
    sleutel TEXT PRIMARY KEY,
    waarde  TEXT NOT NULL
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


def instelling(con: sqlite3.Connection, sleutel: str, standaard=None):
    rij = con.execute("SELECT waarde FROM instelling WHERE sleutel=?", (sleutel,)).fetchone()
    return json.loads(rij[0]) if rij else standaard


def zet_instelling(con: sqlite3.Connection, sleutel: str, waarde) -> None:
    con.execute("INSERT OR REPLACE INTO instelling (sleutel, waarde) VALUES (?, ?)",
                (sleutel, json.dumps(waarde, ensure_ascii=False)))


def cache_opruimen(con: sqlite3.Connection) -> int:
    import time

    return con.execute("DELETE FROM cache WHERE verloopt < ?", (int(time.time()),)).rowcount
