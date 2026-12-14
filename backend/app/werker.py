"""Achtergrondwerk in één thread: exportregels koppelen, nummers verrijken, previews analyseren, aanbevelingen
herberekenen. Bibliotheek gaat voor kandidaten. Alles is hervatbaar: de stand staat in de database.

Uit te zetten met KN_WERKER=0 (tests). `stap()` doet één eenheid werk en is los aan te roepen.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import aanbevelingen, analyse, analyse_kern, bibliotheek, bronnen, db, taal

log = logging.getLogger("knuckles.werker")
BACKEND = Path(__file__).resolve().parents[1]

_stop = threading.Event()
_wakker = threading.Event()
_thread: threading.Thread | None = None
_taak: dict = {"naam": None, "laatste": None, "tekst": "", "fout": None, "uitkomst": None}
_mislukt: dict[tuple[str, int], int] = {}
MAX_POGINGEN = 3
MAX_KANDIDATEN_ANALYSE = 300


def taak_status() -> dict:
    return dict(_taak)


def start_taak(naam: str, fn) -> bool:
    """Een losse, langere taak (bv. profielimport) in een eigen thread. Eén tegelijk."""
    if _taak["naam"]:
        return False
    _taak.update(naam=naam, laatste=naam, tekst="Bezig…", fout=None, uitkomst=None)

    def draai():
        try:
            _taak["uitkomst"] = fn(lambda tekst: _taak.update(tekst=tekst))
        except Exception as exc:  # noqa: BLE001
            log.exception("taak %s", naam)
            _taak["fout"] = str(exc)
        finally:
            _taak.update(naam=None, tekst="")
            wek()

    threading.Thread(target=draai, daemon=True, name=f"kn-{naam}").start()
    return True


def wek() -> None:
    _wakker.set()


def _poging_mislukt(soort: str, tid: int) -> bool:
    """True als het nu definitief mislukt is."""
    k = (soort, tid)
    _mislukt[k] = _mislukt.get(k, 0) + 1
    return _mislukt[k] >= MAX_POGINGEN


# ---------- de stappen ----------


def koppel(con) -> bool:
    con.row_factory = __import__("sqlite3").Row
    rij = con.execute("SELECT * FROM import_rij WHERE status='open' ORDER BY lijst_id IS NULL, id LIMIT 1").fetchone()
    con.row_factory = None
    if not rij:
        return False
    try:
        bibliotheek.koppel_rij(con, dict(rij))
    except bronnen.BronFout:
        if _poging_mislukt("koppel", rij["id"]):
            con.execute("UPDATE import_rij SET status='onbekend' WHERE id=?", (rij["id"],))
        else:
            raise
    db.zet_instelling(con, "kandidaten_vuil", True)
    return True


def _volgende(con, waar: str) -> int | None:
    """Eerst bibliotheek, dan kandidaten (hoogste score eerst)."""
    rij = con.execute(f"SELECT t.id FROM track t WHERE {waar} AND {bibliotheek.IN_BIB} LIMIT 1").fetchone()
    if rij:
        return rij[0]
    rij = con.execute(
        f"""SELECT t.id FROM track t JOIN kandidaat k ON k.track_id = t.id WHERE {waar}
            ORDER BY k.score DESC LIMIT 1"""
    ).fetchone()
    return rij[0] if rij else None


def verrijk(con, tid: int) -> None:
    """Eerst alle bronnen raadplegen (met een commit na elke cache-schrijfactie, zodat de database niet op het
    netwerk wacht), dan in één keer bijwerken."""
    t = bronnen.track_ruw(tid)
    if not t:
        con.execute("UPDATE track SET verrijkt=-1 WHERE id=?", (tid,))
        return
    d = bronnen.volledig(t)
    alb = bronnen.album(con, d["album_id"]) if d["album_id"] else {"genres": [], "jaar": None}
    con.commit()
    mb = bronnen.musicbrainz(con, d["isrc"]) if d["isrc"] else {}
    con.commit()
    meta = {"id": tid, "titel": d["titel"], "artiest": d["artiest"], "album": d["album"], "duur": d["duur"]}
    lt = bronnen.songtekst(con, meta)
    con.commit()
    det = taal.detecteer(lt["tekst"]) if lt["tekst"] else {"taal": None, "zekerheid": 0.0}
    # Deezer geeft vaak de datum van een heruitgave; de eerste uitgave volgens MusicBrainz wint
    jaren = [j for j in (mb.get("jaar"), d["jaar"], alb.get("jaar")) if j]
    bibliotheek.bewaar_track(con, d)
    con.execute(
        """UPDATE track SET dz_genres=?, mb_genres=?, jaar=?, componist=?, werk=?, instrumentaal=?,
             taal=CASE WHEN taal_bron='eigen' THEN taal ELSE ? END,
             taal_bron=CASE WHEN taal_bron='eigen' THEN taal_bron ELSE ? END,
             taal_zeker=CASE WHEN taal_bron='eigen' THEN taal_zeker ELSE ? END,
             verrijkt=1 WHERE id=?""",
        (json.dumps(alb["genres"]), json.dumps(mb.get("genres") or []), min(jaren) if jaren else None,
         mb.get("componist"), mb.get("werk"), int(lt["instrumentaal"]), det["taal"],
         "tekst" if det["taal"] else None, det["zekerheid"], tid),
    )
    if mb.get("mbid_artiest") and d["artiest_id"]:
        con.execute("UPDATE artiest SET mbid=? WHERE id=?", (mb["mbid_artiest"], d["artiest_id"]))


def verrijk_volgende(con) -> bool:
    tid = _volgende(con, "t.verrijkt=0")
    if tid is None:
        return False
    try:
        verrijk(con, tid)
    except bronnen.BronFout:
        if _poging_mislukt("verrijk", tid):
            con.execute("UPDATE track SET verrijkt=-1 WHERE id=?", (tid,))
        else:
            raise
    return True


def analyseer(con, tid: int) -> None:
    rij = con.execute("SELECT dz_bpm, gain FROM track WHERE id=?", (tid,)).fetchone()
    t = bronnen.track_ruw(tid)
    nu = int(time.time())
    if not t or not t.get("preview"):
        con.execute("INSERT OR REPLACE INTO analyse (track_id, status, t) VALUES (?, 'geen-preview', ?)", (tid, nu))
        return
    p = subprocess.run(
        [sys.executable, "-m", "app.analyse", t["preview"]],
        cwd=BACKEND, capture_output=True, text=True, timeout=180,
        preexec_fn=lambda: os.nice(10),  # noqa: PLW1509 - de API blijft voorgaan
    )
    try:
        ruw = json.loads(p.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        ruw = {"fout": (p.stderr or "geen uitvoer")[-300:]}
    if "fout" in ruw:
        log.warning("analyse %s: %s", tid, ruw["fout"])
        con.execute("INSERT OR REPLACE INTO analyse (track_id, status, t) VALUES (?, 'fout', ?)", (tid, nu))
        return
    c = analyse_kern.combineer(ruw, (rij[0] if rij else None) or t.get("bpm") or None, rij[1] if rij else t.get("gain"))
    con.execute(
        """INSERT OR REPLACE INTO analyse (track_id, status, toon, modus, toon_zeker, toon_alt, tempo, tempo_alt,
             tempo_zeker, akkoorden, progressie, progressie_zeker, energie, t)
           VALUES (?, 'klaar', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (tid, c["toon"], c["modus"], c["toon_zeker"], c["toon_alt"], c["tempo"], c["tempo_alt"], c["tempo_zeker"],
         json.dumps(c["akkoorden"]), c["progressie"], c["progressie_zeker"], c["energie"], nu),
    )


def analyseer_volgende(con) -> bool:
    if not analyse.beschikbaar():
        return False
    zonder = "NOT EXISTS (SELECT 1 FROM analyse a WHERE a.track_id = t.id) AND t.verrijkt != 0"
    tid = con.execute(f"SELECT t.id FROM track t WHERE {zonder} AND {bibliotheek.IN_BIB} LIMIT 1").fetchone()
    if not tid:
        tid = con.execute(
            f"""SELECT t.id FROM track t JOIN (SELECT track_id, score FROM kandidaat ORDER BY score DESC LIMIT ?) k
                ON k.track_id = t.id WHERE {zonder} ORDER BY k.score DESC LIMIT 1""",
            (MAX_KANDIDATEN_ANALYSE,),
        ).fetchone()
    if not tid:
        return False
    try:
        analyseer(con, tid[0])
    except (bronnen.BronFout, subprocess.TimeoutExpired):
        if _poging_mislukt("analyse", tid[0]):
            con.execute("INSERT OR REPLACE INTO analyse (track_id, status, t) VALUES (?, 'fout', ?)",
                        (tid[0], int(time.time())))
        else:
            raise
    return True


def herbereken(con) -> bool:
    vuil = db.instelling(con, "kandidaten_vuil", False)
    laatst = db.instelling(con, "kandidaten_t", 0)
    oud = time.time() - laatst > 7 * 86400
    heeft_bib = con.execute(f"SELECT 1 FROM track t WHERE {bibliotheek.IN_BIB} LIMIT 1").fetchone()
    if not heeft_bib or not (vuil or oud) or time.time() - laatst < 60:
        return False
    db.zet_instelling(con, "kandidaten_vuil", False)
    aanbevelingen.herbereken(con)
    db.zet_instelling(con, "kandidaten_t", int(time.time()))
    return True


def stap(data_dir) -> bool:
    """Eén eenheid werk; False als er niets te doen was."""
    with db.verbind(data_dir) as con:
        for fn in (koppel, verrijk_volgende, herbereken, analyseer_volgende):
            if fn(con):
                return True
    return False


def _lus(data_dir) -> None:
    rust = 2.0
    while not _stop.is_set():
        try:
            gedaan = stap(data_dir)
            rust = 0.0 if gedaan else min(300.0, max(5.0, rust * 2))
        except bronnen.BronFout as exc:
            log.warning("bron niet bereikbaar: %s", exc)
            rust = 60.0
        except Exception:  # noqa: BLE001
            log.exception("werker")
            rust = 60.0
        if rust:
            _wakker.wait(rust)
            _wakker.clear()


def start(data_dir) -> None:
    global _thread
    if os.environ.get("KN_WERKER", "1") == "0" or (_thread and _thread.is_alive()):
        return
    _stop.clear()
    _thread = threading.Thread(target=_lus, args=(data_dir,), daemon=True, name="kn-werker")
    _thread.start()


def stop() -> None:
    _stop.set()
    _wakker.set()
