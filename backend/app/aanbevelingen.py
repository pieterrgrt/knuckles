"""Aanbevelingen (fase 1): verwante artiesten van je sterkste artiesten, met uitleg per nummer.

- Zaden: artiesten in de bibliotheek, gewogen naar lijsten, favorieten en luisterbeurten (bibliotheek.gewichten);
  likes zitten via de lijst "Knuckles: likes" in de bibliotheek en tellen dus vanzelf mee.
- Kandidaten: `artist/{id}/related` van de 25 sterkste zaden (Deezer) plus, met KN_LASTFM_KEY, de vergelijkbare
  artiesten volgens Last.fm (op luistergedrag, met een match-score) → top-3 nummers van de 60 beste nieuwe
  artiesten. Noemen beide bronnen dezelfde artiest, dan telt dat op.
- Skips: elk geskipt nummer halveert de score van die artiest.
- Bij het opvragen komt er een bonus bij voor genres die in je profiel hoog staan, en wordt er gefilterd.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import time
from collections import Counter, defaultdict

from . import bibliotheek, bronnen

log = logging.getLogger("knuckles.aanbevelingen")

ZADEN = 25
VERWANT_PER_ZAAD = 12
LASTFM_PER_ZAAD = 15
LASTFM_GEWICHT = 1.0  # één Last.fm-treffer met match 1.0 weegt even zwaar als de eerste Deezer-verwant
ARTIESTEN = 60
PER_ARTIEST = 3
LIKES = "knuckles:likes"


def _zaden(con) -> tuple[list[tuple[int, str, float]], dict[int, dict]]:
    w = bibliotheek.gewichten(con)
    per_artiest: dict[int, float] = Counter()
    info: dict[int, dict] = defaultdict(lambda: {"nummers": 0, "beurten": 0, "naam": ""})
    beurten = dict(con.execute("SELECT track_id, COUNT(*) FROM luister GROUP BY track_id").fetchall())
    for tid, aid, naam in con.execute(f"SELECT t.id, t.artiest_id, t.artiest FROM track t WHERE {bibliotheek.IN_BIB}"):
        if not aid:
            continue
        per_artiest[aid] += w.get(tid, 1.0)
        info[aid]["nummers"] += 1
        info[aid]["beurten"] += beurten.get(tid, 0)
        info[aid]["naam"] = naam
    beste = sorted(per_artiest.items(), key=lambda x: -x[1])[:ZADEN]
    return [(aid, info[aid]["naam"], g) for aid, g in beste], dict(info)


def herbereken(con) -> int:
    zaden, info = _zaden(con)
    if not zaden:
        return 0
    bekende_artiesten = set(info)
    skips = Counter(a for (a,) in con.execute(
        "SELECT artiest_id FROM oordeel WHERE soort='skip' AND artiest_id IS NOT NULL"))
    max_g = zaden[0][2] or 1
    score: dict[int, float] = Counter()
    via: dict[int, list[str]] = defaultdict(list)
    namen: dict[int, str] = {}
    bron: dict[int, set[str]] = defaultdict(set)
    bekende_namen = {bronnen._norm(i["naam"]) for i in info.values()} - {""}
    lastfm = bronnen.lastfm_kan()

    def tel(a_id: int, a_naam: str, zaad: str, punten: float, waar: str) -> None:
        score[a_id] += punten
        if zaad not in via[a_id]:
            via[a_id].append(zaad)
        namen[a_id] = a_naam
        bron[a_id].add(waar)

    for aid, naam, g in zaden:
        verwanten = bronnen.verwant(con, aid)
        con.commit()
        for rang, a in enumerate(verwanten[:VERWANT_PER_ZAAD]):
            if a["id"] in bekende_artiesten:
                continue
            tel(a["id"], a["naam"], naam, (g / max_g) / (1 + rang * 0.3), "deezer")
        if not lastfm:
            continue
        try:
            for a in bronnen.lastfm_vergelijkbaar(con, naam)[:LASTFM_PER_ZAAD]:
                if bronnen._norm(a["naam"]) in bekende_namen or a["match"] <= 0:
                    continue
                dz = bronnen.deezer_artiest(con, a["naam"])
                con.commit()
                if dz and dz["id"] not in bekende_artiesten:
                    tel(dz["id"], dz["naam"], naam, (g / max_g) * a["match"] * LASTFM_GEWICHT, "lastfm")
        except bronnen.BronFout as exc:  # Last.fm mag uitvallen; Deezer alleen is ook goed
            log.warning("Last.fm voor %s: %s", naam, exc)
            lastfm = False
        con.commit()
    for aid, n in skips.items():
        if aid in score:
            score[aid] *= 0.5**n
    bekend = {tid for (tid,) in con.execute(f"SELECT t.id FROM track t WHERE {bibliotheek.IN_BIB}")}
    bekend |= {tid for (tid,) in con.execute("SELECT track_id FROM oordeel")}
    nieuw: list[tuple[int, float, dict]] = []
    for aid, s in sorted(score.items(), key=lambda x: -x[1])[:ARTIESTEN]:
        nummers = bronnen.top(con, aid, PER_ARTIEST + 2)
        con.commit()
        k = 0
        for t in nummers:
            if t["id"] in bekend or k >= PER_ARTIEST:
                continue
            bibliotheek.bewaar_track(con, bronnen.volledig(t))
            redenen = {"via": via[aid][:4], "zaden": {v: info_van(info, zaden, v) for v in via[aid][:4]},
                       "bronnen": sorted(bron[aid])}
            nieuw.append((t["id"], round(s * (1 - 0.15 * k), 4), redenen))
            k += 1
    con.execute("DELETE FROM kandidaat")
    nu = int(time.time())
    con.executemany("INSERT OR REPLACE INTO kandidaat (track_id, score, redenen, t) VALUES (?, ?, ?, ?)",
                    [(tid, s, json.dumps(r, ensure_ascii=False), nu) for tid, s, r in nieuw])
    return len(nieuw)


def info_van(info: dict[int, dict], zaden, naam: str) -> dict:
    for aid, n, _ in zaden:
        if n == naam:
            return {"nummers": info[aid]["nummers"], "beurten": info[aid]["beurten"]}
    return {"nummers": 0, "beurten": 0}


# ---------- opvragen ----------

CAMELOT_MAJEUR = {0: "8B", 7: "9B", 2: "10B", 9: "11B", 4: "12B", 11: "1B", 6: "2B", 1: "3B", 8: "4B", 3: "5B",
                  10: "6B", 5: "7B"}
CAMELOT_MINEUR = {9: "8A", 4: "9A", 11: "10A", 6: "11A", 1: "12A", 8: "1A", 3: "2A", 10: "3A", 5: "4A", 0: "5A",
                  7: "6A", 2: "7A"}


def camelot(toon: str | None, modus: str | None) -> str | None:
    if not toon or not modus:
        return None
    from .analyse_kern import noot

    return (CAMELOT_MAJEUR if modus == "majeur" else CAMELOT_MINEUR)[noot(toon)]


def _uitleg(r: dict, genres_hit: list[str], top_genres: list[str]) -> str:
    via = r.get("via", [])
    delen = []
    if via:
        namen = via[0] if len(via) == 1 else ", ".join(via[:-1]) + " en " + via[-1]
        stats = [r.get("zaden", {}).get(v, {}) for v in via]
        beurten = sum(s.get("beurten", 0) for s in stats)
        nummers = sum(s.get("nummers", 0) for s in stats)
        meervoud = "s" if nummers != 1 else ""
        hoe = f"die je {beurten}× hoorde" if beurten else f"van wie je {nummers} nummer{meervoud} bewaarde"
        waar = r.get("bronnen") or ["deezer"]
        if waar == ["lastfm"]:
            delen.append(f"Last.fm-luisteraars van {namen}, {hoe}, luisteren hier ook naar.")
        else:
            delen.append(f"Verwant aan {namen}, {hoe}.")
            if "lastfm" in waar:
                delen.append("Deezer en Last.fm noemen het allebei.")
    if genres_hit:
        g = genres_hit[0]
        plek = top_genres.index(g) + 1
        delen.append(f"{g[:1].upper() + g[1:]} staat op {plek} in je profiel." if plek > 1
                     else f"{g[:1].upper() + g[1:]} is je meest geluisterde genre.")
    return " ".join(delen)


def lijst(con, taal: str | None = None, genre: str | None = None, decennium: int | None = None,
          camelot_code: str | None = None, tempo_min: float | None = None, tempo_max: float | None = None,
          aantal: int = 40) -> dict:
    prof = bibliotheek.profiel(con)
    top_genres = [g for g, _ in prof["genres"][:10]]
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            f"""SELECT {bibliotheek.TRACK_VELDEN}, k.score, k.redenen FROM kandidaat k JOIN track t ON t.id = k.track_id
                LEFT JOIN analyse a ON a.track_id = t.id
                WHERE NOT EXISTS (SELECT 1 FROM oordeel o WHERE o.track_id = t.id)
                  AND NOT {bibliotheek.IN_BIB}"""
        ).fetchall()
    finally:
        con.row_factory = None
    uit, wacht = [], 0
    for r in rows:
        d = bibliotheek.rij_naar_track(r)
        redenen = json.loads(d.pop("redenen"))
        hit = sorted((g for g in d["genres"] if g in top_genres), key=top_genres.index)
        bonus = sum(1 / (1 + top_genres.index(g)) for g in hit[:3]) * 0.4
        d["score"] = round(d["score"] + bonus, 3)
        d["camelot"] = camelot(d["toon"], d["modus"]) if (d["toon_zeker"] or 0) >= 0.5 else None
        if taal and (d["taal"] or ("instrumentaal" if d["instrumentaal"] else None)) != taal:
            if d["verrijkt"] == 0:
                wacht += 1
            continue
        if genre and not any(genre.lower() in g for g in d["genres"]):
            if d["verrijkt"] == 0:
                wacht += 1
            continue
        if decennium and (not d["jaar"] or d["jaar"] // 10 * 10 != decennium):
            continue
        if camelot_code or tempo_min or tempo_max:
            if d["a_status"] is None:
                wacht += 1
                continue
            if camelot_code and d["camelot"] != camelot_code:
                continue
            tp = d["tempo"] if (d["tempo_zeker"] or 0) >= 0.45 else None
            if not tp:
                continue
            opties = [tp] + ([d["tempo_alt"]] if d["tempo_alt"] else [])
            if not any((tempo_min or 0) <= x <= (tempo_max or 999) for x in opties):
                continue
        d["uitleg"] = _uitleg(redenen, hit, top_genres)
        d["via"] = redenen.get("via", [])
        uit.append(d)
    uit.sort(key=lambda d: -d["score"])
    # niet vijf nummers van dezelfde artiest achter elkaar: per artiest maximaal twee in de eerste ronde
    eerst, later, per = [], [], Counter()
    for d in uit:
        (eerst if per[d["artiest_id"]] < 2 else later).append(d)
        per[d["artiest_id"]] += 1
    return {"nummers": (eerst + later)[:aantal], "totaal": len(uit), "wacht": wacht}


def oordeel(con, track_id: int, soort: str) -> None:
    """like: in de lijst 'Knuckles: likes' (wordt een zaad); skip: artiest weegt minder."""
    rij = con.execute("SELECT artiest_id FROM track WHERE id=?", (track_id,)).fetchone()
    con.execute("INSERT OR REPLACE INTO oordeel (track_id, artiest_id, soort, t) VALUES (?, ?, ?, ?)",
                (track_id, rij[0] if rij else None, soort, int(time.time())))
    lid = bibliotheek.lijst_id(con, "Knuckles: likes", "knuckles", LIKES)
    if soort == "like":
        bibliotheek.zet_in_lijst(con, lid, track_id, int(time.time()))
    else:
        con.execute("DELETE FROM in_lijst WHERE lijst_id=? AND track_id=?", (lid, track_id))
    from . import db

    db.zet_instelling(con, "kandidaten_vuil", True)


def wis_oordeel(con, track_id: int) -> None:
    con.execute("DELETE FROM oordeel WHERE track_id=?", (track_id,))
