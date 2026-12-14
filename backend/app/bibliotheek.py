"""Bibliotheek (fase 1): import uit de Deezer-export en een openbaar Deezer-profiel, opslag, queries en profiel.

De export is nog niet gezien (zie docs/haalbaarheid.md §4), dus de importer herkent tabbladen en kolommen op naam,
in het Engels, Frans, Duits en Nederlands, en rapporteert per tabblad wat hij ermee deed. Exportregels komen eerst
in `import_rij`; de werker koppelt ze aan een Deezer-track (ISRC, anders artiest + titel).
"""

from __future__ import annotations

import csv
import io
import json
import re
import time
import zipfile
from collections import Counter
from datetime import UTC, datetime

from . import bronnen, db

# ---------- opslaan ----------


def bewaar_track(con, d: dict) -> int:
    """Upsert van een track (velden uit bronnen.volledig). Bestaande verrijking blijft staan."""
    nu = int(time.time())
    if d.get("artiest_id"):
        con.execute(
            """INSERT INTO artiest (id, naam, foto) VALUES (?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET naam=excluded.naam,
                 foto=CASE WHEN excluded.foto != '' THEN excluded.foto ELSE artiest.foto END""",
            (d["artiest_id"], d["artiest"], d.get("artiest_foto") or ""),
        )
    con.execute(
        """INSERT INTO track (id, isrc, titel, artiest_id, artiest, album_id, album, hoes, duur, jaar, rank, dz_bpm,
                              gain, t)
           VALUES (:id, :isrc, :titel, :artiest_id, :artiest, :album_id, :album, :hoes, :duur, :jaar, :rank, :dz_bpm,
                   :gain, :t)
           ON CONFLICT(id) DO UPDATE SET
             titel=excluded.titel, artiest=excluded.artiest, artiest_id=COALESCE(excluded.artiest_id, track.artiest_id),
             album=CASE WHEN excluded.album != '' THEN excluded.album ELSE track.album END,
             album_id=COALESCE(excluded.album_id, track.album_id),
             hoes=CASE WHEN excluded.hoes != '' THEN excluded.hoes ELSE track.hoes END,
             isrc=COALESCE(excluded.isrc, track.isrc), jaar=COALESCE(track.jaar, excluded.jaar),
             rank=COALESCE(excluded.rank, track.rank), dz_bpm=COALESCE(excluded.dz_bpm, track.dz_bpm),
             gain=COALESCE(excluded.gain, track.gain)""",
        {**{k: d.get(k) for k in ("id", "isrc", "titel", "artiest_id", "artiest", "album_id", "album", "hoes",
                                   "duur", "jaar", "rank", "dz_bpm", "gain")},
         "album": d.get("album") or "", "hoes": d.get("hoes") or "", "duur": d.get("duur") or 0, "t": nu},
    )
    return d["id"]


def lijst_id(con, naam: str, bron: str, extern_id: str) -> int:
    rij = con.execute("SELECT id FROM lijst WHERE extern_id=?", (extern_id,)).fetchone()
    if rij:
        con.execute("UPDATE lijst SET naam=? WHERE id=?", (naam, rij[0]))
        return rij[0]
    return con.execute("INSERT INTO lijst (naam, bron, extern_id) VALUES (?, ?, ?)", (naam, bron, extern_id)).lastrowid


def zet_in_lijst(con, lid: int, track_id: int, toegevoegd: int | None = None) -> None:
    con.execute("INSERT OR IGNORE INTO in_lijst (lijst_id, track_id, toegevoegd) VALUES (?, ?, ?)",
                (lid, track_id, toegevoegd))


# ---------- openbaar Deezer-profiel ----------


def profiel_id(invoer: str) -> int | None:
    """'12345', 'https://www.deezer.com/nl/profile/12345' of 'deezer.com/profile/12345/playlists' → 12345."""
    m = re.search(r"profile/(\d+)", invoer) or re.fullmatch(r"\s*(\d+)\s*", invoer)
    return int(m.group(1)) if m else None


def importeer_profiel(con, user_id: int, voortgang=lambda tekst: None) -> dict:
    """Favorieten en eigen openbare afspeellijsten. Lijsten worden opnieuw opgebouwd (wat eruit is, gaat eruit)."""
    gebruiker = bronnen.gebruiker(user_id)
    if not gebruiker:
        raise bronnen.BronFout("Dit Deezer-profiel bestaat niet of is niet openbaar.")
    stats = {"naam": gebruiker.get("name", ""), "lijsten": 0, "nummers": 0}
    voortgang("Favorieten ophalen…")
    favs = bronnen.favorieten(user_id)
    lid = lijst_id(con, "Favorieten", "favorieten", f"dz-user:{user_id}:favorieten")
    _vervang_lijst(con, lid, [(t, t.get("time_add")) for t in favs if t.get("type", "track") == "track"])
    stats["nummers"] += len(favs)
    con.commit()
    lijsten = bronnen.afspeellijsten(user_id)
    for i, p in enumerate(lijsten):
        voortgang(f"Afspeellijst {i + 1}/{len(lijsten)}: {p.get('title', '')}")
        tracks = bronnen.lijst_tracks(p["id"])
        lid = lijst_id(con, p.get("title", "Afspeellijst"), "afspeellijst", f"dz-playlist:{p['id']}")
        _vervang_lijst(con, lid, [(t, t.get("time_add")) for t in tracks if t.get("type", "track") == "track"])
        stats["lijsten"] += 1
        stats["nummers"] += len(tracks)
        con.commit()
    db.zet_instelling(con, "deezer_gebruiker", {"id": user_id, "naam": stats["naam"], "t": int(time.time())})
    return stats


def _vervang_lijst(con, lid: int, items: list[tuple[dict, int | None]]) -> None:
    con.execute("DELETE FROM in_lijst WHERE lijst_id=?", (lid,))
    for t, toegevoegd in items:
        if not t.get("id"):
            continue
        bewaar_track(con, bronnen.volledig(t))
        zet_in_lijst(con, lid, t["id"], toegevoegd)


# ---------- Last.fm ----------


def lastfm_naam(invoer: str) -> str | None:
    """'pieter', 'https://www.last.fm/user/pieter' of 'last.fm/nl/user/pieter/library' → 'pieter'."""
    invoer = invoer.strip()
    m = re.search(r"last\.fm/(?:[a-z]{2}/)?user/([^/?#\s]+)", invoer, re.I)
    if m:
        return m.group(1)
    return invoer if re.fullmatch(r"[A-Za-z][\w.-]{1,30}", invoer) else None


def importeer_lastfm(con, naam: str, voortgang=lambda tekst: None) -> dict:
    """Loved tracks (als lijst) en de luistergeschiedenis. Een tweede import haalt alleen nieuwe scrobbles op."""
    gebruiker = bronnen.lastfm_gebruiker(naam)
    if not gebruiker:
        raise bronnen.BronFout("Dit Last.fm-account bestaat niet.")
    naam = gebruiker["naam"]
    vorige = db.instelling(con, "lastfm_gebruiker") or {}
    vanaf = vorige.get("tot") if (vorige.get("naam") or "").lower() == naam.lower() else None
    stats = {"naam": naam, "loved": 0, "scrobbles": 0, "nieuw": 0}

    voortgang("Loved tracks ophalen…")
    lid = lijst_id(con, "Loved (Last.fm)", "lastfm", f"lastfm:{naam.lower()}:loved")
    for n in bronnen.lastfm_loved(naam):
        stats["nieuw"] += rij_toevoegen(con, None, n["titel"], n["artiest"], n["album"], lid, n["t"]) == "nieuw"
        stats["loved"] += 1
    con.commit()

    tot = vanaf or 0
    for pagina, totaal, nummers in bronnen.lastfm_scrobbles(naam, vanaf):
        voortgang(f"Scrobbles: pagina {pagina} van {totaal}")
        for n in nummers:
            stats["nieuw"] += rij_toevoegen(con, None, n["titel"], n["artiest"], n["album"], None, n["t"],
                                            "last.fm") == "nieuw"
            stats["scrobbles"] += 1
            tot = max(tot, n["t"])
        con.commit()
    # 'tot' pas na een volledige run: bij een afgebroken import begint de volgende weer vooraan (dubbele
    # beurten vallen dan weg in rij_toevoegen en voeg_luister)
    db.zet_instelling(con, "lastfm_gebruiker", {"naam": naam, "t": int(time.time()), "tot": tot,
                                                "scrobbles": gebruiker["scrobbles"]})
    return stats


# ---------- AVG-export ----------

KOLOMMEN = {
    "titel": ["song title", "title", "track title", "track", "song", "titre", "titre du morceau", "titel",
              "songtitel", "track name", "nom du titre", "morceau"],
    "artiest": ["artist", "artist name", "artists", "artiste", "interprète", "künstler", "kunstler", "artiest",
                "interpret"],
    "album": ["album title", "album", "titre de l'album", "albumtitel", "album name"],
    "isrc": ["isrc"],
    "datum": ["date", "datum", "timestamp", "played at", "listened at", "date d'écoute", "added at", "date added",
              "added", "date d'ajout", "hinzugefügt", "toegevoegd"],
    "luisterduur": ["listening time", "listening duration", "durée d'écoute", "hördauer", "luistertijd", "duration"],
    "platform": ["platform name", "platform", "plateforme", "plattform"],
    "lijst": ["playlist name", "playlist title", "playlist", "nom de la playlist", "titre de la playlist",
              "afspeellijst"],
}
SOORTEN = {
    "geschiedenis": ["history", "historique", "écoute", "listening", "verlauf", "geschiedenis", "streams"],
    "favorieten": ["favourite", "favorite", "favoris", "loved", "coup", "liked", "favoriten", "favorieten",
                   "songs"],
    "afspeellijst": ["playlist", "afspeellijst"],
}
MIN_LUISTER = 30  # seconden: korter telt niet als luisterbeurt


def _kop(cellen: list) -> dict[str, int]:
    namen = [str(c or "").strip().lower() for c in cellen]
    uit: dict[str, int] = {}
    for veld, aliassen in KOLOMMEN.items():
        for alias in aliassen:  # eerst exacte namen, op volgorde van voorkeur
            if alias in namen and namen.index(alias) not in uit.values():
                uit[veld] = namen.index(alias)
                break
    return uit


def _tijd(waarde) -> int | None:
    if waarde is None or waarde == "":
        return None
    if isinstance(waarde, datetime):
        return int((waarde if waarde.tzinfo else waarde.replace(tzinfo=UTC)).timestamp())
    if isinstance(waarde, int | float):
        return int(waarde / 1000 if waarde > 1e11 else waarde) if waarde > 1e8 else None
    s = str(waarde).strip()
    if s.isdigit():
        return _tijd(int(s))
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M",
                "%d-%m-%Y %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return int(datetime.strptime(s[:19], fmt).replace(tzinfo=UTC).timestamp())
        except ValueError:
            continue
    try:
        return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def _seconden(waarde) -> float | None:
    if waarde is None or waarde == "":
        return None
    if isinstance(waarde, int | float):
        return float(waarde)
    s = str(waarde).strip()
    if re.fullmatch(r"\d+(\.\d+)?", s):
        return float(s)
    m = re.fullmatch(r"(?:(\d+):)?(\d+):(\d+)", s)
    if m:
        return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
    return None


def tabellen(naam: str, inhoud: bytes) -> list[tuple[str, list[list]]]:
    """(tabbladnaam, rijen) uit .xlsx, .csv of een .zip met die bestanden."""
    laag = naam.lower()
    if laag.endswith(".zip"):
        uit = []
        with zipfile.ZipFile(io.BytesIO(inhoud)) as z:
            for info in z.infolist():
                if info.file_size > 200_000_000 or info.is_dir():
                    continue
                if info.filename.lower().endswith((".xlsx", ".csv")):
                    uit += [(f"{info.filename} › {t}" if t != info.filename else t, r)
                            for t, r in tabellen(info.filename, z.read(info))]
        return uit
    if laag.endswith(".csv"):
        tekst = inhoud.decode("utf-8-sig", errors="replace")
        try:
            dialect = csv.Sniffer().sniff(tekst[:4000], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        return [(naam, list(csv.reader(io.StringIO(tekst), dialect)))]
    if laag.endswith(".xlsx"):
        import openpyxl

        wb = openpyxl.load_workbook(io.BytesIO(inhoud), read_only=True, data_only=True)
        try:
            return [(ws.title, [list(r) for r in ws.iter_rows(values_only=True)]) for ws in wb.worksheets]
        finally:
            wb.close()
    raise ValueError("Onbekend bestandstype: gebruik .xlsx, .csv of .zip.")


def _soort(tabblad: str, kop: dict) -> str | None:
    t = tabblad.lower()
    for soort in ("geschiedenis", "afspeellijst", "favorieten"):
        if any(w in t for w in SOORTEN[soort]):
            if soort == "afspeellijst" and "lijst" not in kop and any(w in t for w in SOORTEN["favorieten"][:5]):
                return "favorieten"
            return soort
    if "luisterduur" in kop or "platform" in kop:
        return "geschiedenis"
    if "lijst" in kop:
        return "afspeellijst"
    return None


def _sleutel(isrc: str | None, artiest: str, titel: str) -> str:
    return f"isrc:{isrc.upper()}" if isrc else f"naam:{bronnen._norm(artiest)}|{bronnen._norm(titel)}"


def rij_toevoegen(con, isrc: str | None, titel: str, artiest: str, album: str, lid: int | None,
                  moment: int | None, platform: str = "") -> str:
    """Eén nummer uit een import in `import_rij` (de werker koppelt het later aan Deezer). Zonder lijst is het een
    luisterbeurt op `moment`. Geeft 'nieuw' of 'bekend'."""
    sleutel = _sleutel(isrc, artiest, titel) + (f"|lijst:{lid}" if lid else "|geschiedenis")
    bestaand = con.execute("SELECT id, momenten, track_id FROM import_rij WHERE sleutel=?", (sleutel,)).fetchone()
    if bestaand:
        if not lid and moment:
            momenten = set(json.loads(bestaand[1])) | {moment}
            con.execute("UPDATE import_rij SET momenten=? WHERE id=?", (json.dumps(sorted(momenten)), bestaand[0]))
            if bestaand[2]:  # al gekoppeld: direct als luisterbeurt
                voeg_luister(con, bestaand[2], moment, platform)
        return "bekend"
    con.execute(
        """INSERT INTO import_rij (sleutel, isrc, titel, artiest, album, lijst_id, toegevoegd, momenten)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (sleutel, isrc, titel, artiest, album, lid, moment if lid else None,
         json.dumps([moment] if moment and not lid else [])),
    )
    return "nieuw"


DUBBEL = 300  # seconden: zelfde nummer binnen 5 minuten is dezelfde beurt (bv. Deezer-export én Last.fm-scrobble)


def voeg_luister(con, track_id: int, moment: int, platform: str = "") -> bool:
    if con.execute("SELECT 1 FROM luister WHERE track_id=? AND t BETWEEN ? AND ?",
                   (track_id, moment - DUBBEL, moment + DUBBEL)).fetchone():
        return False
    con.execute("INSERT INTO luister (track_id, t, platform) VALUES (?, ?, ?)", (track_id, moment, platform[:40]))
    return True


def importeer_export(con, naam: str, inhoud: bytes) -> dict:
    """Leest de export in `import_rij` (en lijsten). De werker koppelt daarna. Geeft een verslag per tabblad."""
    verslag = []
    totaal = Counter()
    for tabblad, rijen in tabellen(naam, inhoud):
        kop, start = {}, 0
        for i, rij in enumerate(rijen[:6]):
            k = _kop(rij)
            if "titel" in k and ("artiest" in k or "isrc" in k):
                kop, start = k, i + 1
                break
        soort = _soort(tabblad, kop) if kop else None
        if not soort:
            verslag.append({"tabblad": tabblad, "soort": None, "regels": len(rijen),
                            "uitleg": "overgeslagen (geen nummers herkend)"})
            continue
        geteld = Counter()
        for rij in rijen[start:]:
            def veld(v, rij=rij, kop=kop):
                i = kop.get(v)
                return rij[i] if i is not None and i < len(rij) else None

            titel = str(veld("titel") or "").strip()
            artiest = str(veld("artiest") or "").strip()
            isrc = str(veld("isrc") or "").strip().upper() or None
            if not titel and not isrc:
                continue
            if isrc and not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{3}\d{7}", isrc):
                isrc = None
            moment = _tijd(veld("datum"))
            if soort == "geschiedenis":
                duur = _seconden(veld("luisterduur"))
                if duur is not None and duur < MIN_LUISTER:
                    geteld["te kort"] += 1
                    continue
                lid = None
            elif soort == "favorieten":
                lid = lijst_id(con, "Favorieten (export)", "export", "export:favorieten")
            else:
                lnaam = str(veld("lijst") or tabblad).strip() or tabblad
                lid = lijst_id(con, lnaam, "export", f"export:lijst:{lnaam.lower()}")
            geteld[rij_toevoegen(con, isrc, titel, artiest, str(veld("album") or "").strip(), lid, moment,
                                 str(veld("platform") or ""))] += 1
        totaal.update(geteld)
        velden = ", ".join(sorted(kop))
        verslag.append({"tabblad": tabblad, "soort": soort, "regels": len(rijen) - start, **geteld,
                        "uitleg": f"kolommen herkend: {velden}"})
    db.zet_instelling(con, "laatste_export", {"naam": naam, "t": int(time.time()), "verslag": verslag})
    return {"verslag": verslag, "nieuw": totaal["nieuw"], "bekend": totaal["bekend"]}


def koppel_rij(con, rij: dict) -> str:
    """Eén exportregel aan een Deezer-track koppelen. Geeft de nieuwe status."""
    t = None
    if rij["isrc"]:
        t = bronnen.via_isrc(rij["isrc"])
    if not t and rij["titel"] and rij["artiest"]:
        t = bronnen.zoek_track(rij["artiest"], rij["titel"])
    if not t or not t.get("id"):
        con.execute("UPDATE import_rij SET status='onbekend' WHERE id=?", (rij["id"],))
        return "onbekend"
    tid = bewaar_track(con, bronnen.volledig(t))
    if rij["lijst_id"]:
        zet_in_lijst(con, rij["lijst_id"], tid, rij["toegevoegd"])
    for moment in json.loads(rij["momenten"] or "[]"):
        voeg_luister(con, tid, moment)
    con.execute("UPDATE import_rij SET status='gekoppeld', track_id=? WHERE id=?", (tid, rij["id"]))
    return "gekoppeld"


# ---------- queries ----------

IN_BIB = ("(EXISTS (SELECT 1 FROM in_lijst l WHERE l.track_id = t.id)"
          " OR EXISTS (SELECT 1 FROM luister u WHERE u.track_id = t.id))")

TRACK_VELDEN = """t.id, t.titel, t.artiest, t.artiest_id, t.album, t.hoes, t.duur, t.jaar, t.dz_bpm, t.gain,
    t.dz_genres, t.mb_genres, t.componist, t.werk, t.taal, t.taal_bron, t.taal_zeker, t.instrumentaal,
    t.verrijkt, t.rank,
    a.status AS a_status, a.toon, a.modus, a.toon_zeker, a.toon_alt, a.tempo, a.tempo_alt, a.tempo_zeker,
    a.akkoorden, a.progressie, a.progressie_zeker, a.energie"""


def rij_naar_track(r) -> dict:
    d = dict(r)
    d["dz_genres"] = json.loads(d.get("dz_genres") or "[]")
    d["mb_genres"] = json.loads(d.get("mb_genres") or "[]")
    d["genres"] = genres_van(d)
    d["akkoorden"] = json.loads(d.get("akkoorden") or "[]")
    d["instrumentaal"] = bool(d.get("instrumentaal"))
    return d


def genres_van(d: dict) -> list[str]:
    """Fijne MusicBrainz-genres eerst, anders de grove Deezer-genres (kleine letters)."""
    gs = list(d.get("mb_genres") or [])
    for g in d.get("dz_genres") or []:
        if g.lower() not in gs and len(gs) < 4:
            gs.append(g.lower())
    return gs


def tracks(con, lijst: int | None = None, alleen_bib: bool = True, ids: list[int] | None = None) -> list[dict]:
    con.row_factory = __import__("sqlite3").Row
    waar, args = [], []
    if alleen_bib:
        waar.append(IN_BIB)
    if lijst:
        waar.append("EXISTS (SELECT 1 FROM in_lijst l WHERE l.track_id = t.id AND l.lijst_id = ?)")
        args.append(lijst)
    if ids is not None:
        waar.append(f"t.id IN ({','.join('?' * len(ids))})" if ids else "0")
        args += ids
    sql = f"""SELECT {TRACK_VELDEN},
              (SELECT COUNT(*) FROM luister u WHERE u.track_id = t.id) AS beurten,
              (SELECT group_concat(l.lijst_id) FROM in_lijst l WHERE l.track_id = t.id) AS lijsten
              FROM track t LEFT JOIN analyse a ON a.track_id = t.id
              {"WHERE " + " AND ".join(waar) if waar else ""}
              ORDER BY t.artiest COLLATE NOCASE, t.titel COLLATE NOCASE"""
    try:
        uit = []
        for r in con.execute(sql, args):
            d = rij_naar_track(r)
            d["lijsten"] = [int(x) for x in (d["lijsten"] or "").split(",") if x]
            uit.append(d)
        return uit
    finally:
        con.row_factory = None


def lijsten(con) -> list[dict]:
    rows = con.execute(
        """SELECT l.id, l.naam, l.bron, COUNT(i.track_id) FROM lijst l LEFT JOIN in_lijst i ON i.lijst_id = l.id
           GROUP BY l.id ORDER BY l.bron != 'favorieten', l.naam COLLATE NOCASE"""
    ).fetchall()
    return [{"id": i, "naam": n, "bron": b, "aantal": a} for i, n, b, a in rows]


def status(con) -> dict:
    q = lambda sql, *a: con.execute(sql, a).fetchone()[0]  # noqa: E731
    return {
        "bibliotheek": q(f"SELECT COUNT(*) FROM track t WHERE {IN_BIB}"),
        "lijsten": q("SELECT COUNT(*) FROM lijst"),
        "luisterbeurten": q("SELECT COUNT(*) FROM luister"),
        "te_koppelen": q("SELECT COUNT(*) FROM import_rij WHERE status='open'"),
        "onbekend": q("SELECT COUNT(*) FROM import_rij WHERE status='onbekend'"),
        "te_verrijken": q(f"SELECT COUNT(*) FROM track t WHERE verrijkt=0 AND {IN_BIB}"),
        "te_analyseren": q(f"""SELECT COUNT(*) FROM track t WHERE {IN_BIB}
                               AND NOT EXISTS (SELECT 1 FROM analyse a WHERE a.track_id = t.id)"""),
        "geanalyseerd": q("SELECT COUNT(*) FROM analyse WHERE status='klaar'"),
        "kandidaten": q("SELECT COUNT(*) FROM kandidaat"),
        "deezer": db.instelling(con, "deezer_gebruiker"),
        "export": db.instelling(con, "laatste_export"),
        "lastfm": db.instelling(con, "lastfm_gebruiker"),
        "lastfm_kan": bronnen.lastfm_kan(),
    }


# ---------- profiel ----------

NOTEN = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


def gewichten(con) -> dict[int, float]:
    """Hoe sterk elk bibliotheeknummer meetelt: 1 per lijst (favorieten 2) + log van luisterbeurten."""
    import math

    w: dict[int, float] = Counter()
    for tid, bron in con.execute("SELECT i.track_id, l.bron FROM in_lijst i JOIN lijst l ON l.id = i.lijst_id"):
        w[tid] += 2.0 if bron in ("favorieten", "export", "lastfm") else 1.0
    for tid, n in con.execute("SELECT track_id, COUNT(*) FROM luister GROUP BY track_id"):
        w[tid] += 1 + math.log2(n)
    return dict(w)


def profiel(con) -> dict:
    ts = {t["id"]: t for t in tracks(con)}
    w = gewichten(con)
    genres, talen, artiesten, tonen, tempi, decennia = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
    for tid, t in ts.items():
        g = w.get(tid, 1.0)
        for i, genre in enumerate(t["genres"][:3]):
            genres[genre] += g / (1 + i * 0.5)
        if t["taal"]:
            talen[t["taal"]] += 1
        elif t["instrumentaal"]:
            talen["instrumentaal"] += 1
        artiesten[t["artiest"]] += g
        if t["a_status"] == "klaar" and t["toon"] and (t["toon_zeker"] or 0) >= 0.5:
            tonen[f"{t['toon']} {t['modus']}"] += 1
        if t["a_status"] == "klaar" and t["tempo"] and (t["tempo_zeker"] or 0) >= 0.5:
            tempi[int(t["tempo"] // 10 * 10)] += 1
        if t["jaar"]:
            decennia[t["jaar"] // 10 * 10] += 1
    momenten = [[0] * 24 for _ in range(7)]
    from zoneinfo import ZoneInfo

    zone = ZoneInfo("Europe/Berlin")  # Pieter woont in Berlijn; de container draait in UTC
    for (moment,) in con.execute("SELECT t FROM luister"):
        d = datetime.fromtimestamp(moment, tz=zone)
        momenten[d.weekday()][d.hour] += 1
    return {
        "aantal": len(ts),
        "genres": genres.most_common(15),
        "talen": talen.most_common(),
        "artiesten": [(a, round(n, 1)) for a, n in artiesten.most_common(15)],
        "toonsoorten": tonen.most_common(12),
        "tempi": sorted(tempi.items()),
        "decennia": sorted(decennia.items()),
        "momenten": momenten,
        "luisterbeurten": sum(map(sum, momenten)),
    }
