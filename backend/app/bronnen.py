"""Externe bronnen: de publieke Deezer API, MusicBrainz en LRCLIB (zonder sleutel) en Last.fm (met KN_LASTFM_KEY).
Alles gaat via de cache in SQLite.

- Deezer-metadata: 7 dagen. Preview-links zijn ondertekend en verlopen na 15 minuten (zie docs/haalbaarheid.md),
  dus `track()` haalt ze altijd vers op en de cache bewaart ze niet.
- Songteksten (LRCLIB): 30 dagen, alleen in de cache. Ze verlaten Knuckles niet.
"""

from __future__ import annotations

import hashlib
import threading
import time

import httpx

from . import db

UA = "Knuckles/0.2 (persoonlijke app; https://knuckles.regoort.me)"
DEEZER = "https://api.deezer.com"
LRCLIB = "https://lrclib.net/api"
MUSICBRAINZ = "https://musicbrainz.org/ws/2"
LASTFM = "https://ws.audioscrobbler.com/2.0/"

# Minimale tijd tussen twee verzoeken per bron: Deezer staat 50 per 5 s toe, MusicBrainz 1 per seconde,
# Last.fm vraagt om niet meer dan 5 per seconde.
TEMPO = {DEEZER: 0.13, MUSICBRAINZ: 1.1, LRCLIB: 0.2, LASTFM: 0.25}
_laatst: dict[str, float] = {}
_slot = threading.Lock()


def _wacht(url: str) -> None:
    for basis, pauze in TEMPO.items():
        if url.startswith(basis):
            with _slot:
                nu = time.monotonic()
                volgende = max(nu, _laatst.get(basis, 0) + pauze)
                _laatst[basis] = volgende
            if volgende > nu:
                time.sleep(volgende - nu)
            return


class BronFout(Exception):
    pass


def _get(url: str, params: dict | None = None) -> dict | list | None:
    headers = {"User-Agent": UA, "Accept-Language": "en"}
    for poging in range(3):  # LRCLIB en MusicBrainz geven af en toe een 503: twee keer opnieuw, met een pauze
        _wacht(url)
        try:
            r = httpx.get(url, params=params, headers=headers, timeout=12)
        except httpx.HTTPError as exc:
            raise BronFout(f"{url}: {exc}") from exc
        if r.status_code not in (502, 503, 504) or poging == 2:
            break
        time.sleep(0.8 * (poging + 1))
    if r.status_code == 404:
        return None
    if r.status_code >= 400:
        raise BronFout(f"{url}: HTTP {r.status_code}")
    data = r.json()
    if isinstance(data, dict) and "error" in data and url.startswith(DEEZER):
        if data["error"].get("code") == 800:  # Deezer: geen resultaat
            return None
        raise BronFout(f"Deezer: {data['error'].get('message', 'fout')}")
    return data


def _kort(t: dict) -> dict:
    album = t.get("album") or {}
    return {
        "id": t["id"],
        "titel": t.get("title", ""),
        "artiest": (t.get("artist") or {}).get("name", ""),
        "album": album.get("title", ""),
        "hoes": album.get("cover_medium") or album.get("cover") or "",
        "duur": t.get("duration", 0),
    }


def zoek(con, q: str) -> list[dict]:
    q = q.strip()
    if not q:
        return []
    sleutel = "dz-zoek:" + hashlib.sha1(q.lower().encode()).hexdigest()
    if (hit := db.cache_lees(con, sleutel)) is not None:
        return hit
    data = _get(f"{DEEZER}/search", {"q": q, "limit": 20}) or {}
    uit = [_kort(t) for t in data.get("data", []) if t.get("type", "track") == "track"]
    db.cache_zet(con, sleutel, uit, 7)
    return uit


def track(con, track_id: int) -> dict:
    """Metadata (gecachet) plus een verse preview-link (nooit gecachet)."""
    t = _get(f"{DEEZER}/track/{track_id}")
    if not t:
        raise BronFout("Dit nummer bestaat niet (meer) op Deezer.")
    uit = _kort(t) | {
        "isrc": t.get("isrc", ""),
        "bpm": t.get("bpm") or None,
        "jaar": (t.get("release_date") or "")[:4],
        "link": t.get("link") or f"https://www.deezer.com/track/{track_id}",
        "preview": t.get("preview") or "",
        "hoes_groot": (t.get("album") or {}).get("cover_big", ""),
    }
    db.cache_zet(con, f"dz-track:{track_id}", {k: v for k, v in uit.items() if k != "preview"}, 7)
    return uit


def track_meta(con, track_id: int) -> dict:
    if (hit := db.cache_lees(con, f"dz-track:{track_id}")) is not None:
        return hit
    return {k: v for k, v in track(con, track_id).items() if k != "preview"}


def songtekst(con, meta: dict) -> dict:
    """{'tekst': str | None, 'instrumentaal': bool}. Eerst exact (artiest, titel, album, duur), dan zoeken."""
    sleutel = f"lrclib:{meta['id']}"
    if (hit := db.cache_lees(con, sleutel)) is not None:
        return hit
    try:
        data = _get(
            f"{LRCLIB}/get",
            {
                "artist_name": meta["artiest"],
                "track_name": meta["titel"],
                "album_name": meta["album"],
                "duration": meta["duur"],
            },
        )
    except BronFout:
        data = None  # /get faalt soms (503) waar /search wel werkt
    if not data:
        try:
            lijst = _get(f"{LRCLIB}/search", {"artist_name": meta["artiest"], "track_name": meta["titel"]}) or []
        except BronFout as exc:
            return {"tekst": None, "instrumentaal": False, "fout": f"LRCLIB is nu niet bereikbaar ({exc})."}
        # dichtst bij de juiste duur, met tekst
        lijst = [x for x in lijst if x.get("plainLyrics") or x.get("instrumental")]
        lijst.sort(key=lambda x: abs((x.get("duration") or 0) - meta["duur"]))
        data = lijst[0] if lijst else None
    uit = {
        "tekst": (data or {}).get("plainLyrics") or None,
        "instrumentaal": bool((data or {}).get("instrumental")),
    }
    db.cache_zet(con, sleutel, uit, 30 if data else 2)
    return uit


# ---------- Deezer: profiel, lijsten, artiesten (fase 1) ----------

def volledig(t: dict) -> dict:
    """Een Deezer-track (uit zoeken, lijst of track/{id}) naar de velden van de tabel `track`."""
    album = t.get("album") or {}
    artiest = t.get("artist") or {}
    jaar = (t.get("release_date") or album.get("release_date") or "")[:4]
    return {
        "id": t["id"],
        "isrc": t.get("isrc") or None,
        "titel": t.get("title", ""),
        "artiest_id": artiest.get("id"),
        "artiest": artiest.get("name", ""),
        "artiest_foto": artiest.get("picture_medium") or "",
        "album_id": album.get("id"),
        "album": album.get("title", ""),
        "hoes": album.get("cover_medium") or album.get("cover") or "",
        "duur": t.get("duration", 0),
        "jaar": int(jaar) if jaar.isdigit() and jaar != "0000" else None,
        "rank": t.get("rank"),
        "dz_bpm": t.get("bpm") or None,
        "gain": t.get("gain"),
    }


def pagina_s(url: str, maximum: int = 5000) -> list[dict]:
    """Alle items van een gepagineerde Deezer-lijst (`next`-links)."""
    uit: list[dict] = []
    params: dict | None = {"limit": 100}
    while url and len(uit) < maximum:
        data = _get(url, params) or {}
        uit.extend(data.get("data", []))
        url, params = data.get("next"), None
    return uit[:maximum]


def gebruiker(user_id: int) -> dict | None:
    return _get(f"{DEEZER}/user/{user_id}")


def favorieten(user_id: int) -> list[dict]:
    return pagina_s(f"{DEEZER}/user/{user_id}/tracks")


def afspeellijsten(user_id: int) -> list[dict]:
    """Alleen lijsten die deze gebruiker zelf maakte (niet de gevolgde)."""
    return [p for p in pagina_s(f"{DEEZER}/user/{user_id}/playlists")
            if (p.get("creator") or {}).get("id") in (None, user_id) and not p.get("is_loved_track")]


def lijst_tracks(playlist_id: int) -> list[dict]:
    return pagina_s(f"{DEEZER}/playlist/{playlist_id}/tracks")


def track_ruw(track_id: int) -> dict | None:
    return _get(f"{DEEZER}/track/{track_id}")


def via_isrc(isrc: str) -> dict | None:
    return _get(f"{DEEZER}/track/isrc:{isrc}")


def zoek_track(artiest: str, titel: str) -> dict | None:
    """Beste treffer voor artiest + titel (geavanceerd zoeken, dan vrij)."""
    for q in (f'artist:"{artiest}" track:"{titel}"', f"{artiest} {titel}"):
        data = _get(f"{DEEZER}/search", {"q": q, "limit": 5}) or {}
        for t in data.get("data", []):
            if _lijkt(t.get("artist", {}).get("name", ""), artiest) and _lijkt(t.get("title", ""), titel):
                return t
    return None


def _norm(s: str) -> str:
    import re
    import unicodedata

    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"\(.*?\)|\[.*?\]| - .*$|feat\..*$", "", s)
    return re.sub(r"[^a-z0-9]+", "", s)


def zelfde_naam(a: str, b: str) -> bool:
    """Zelfde artiest? Genormaliseerd vergelijken; namen zonder Latijnse letters (bv. 坂本龍一) letterlijk."""
    na, nb = _norm(a), _norm(b)
    if na and nb:
        return na == nb
    return a.casefold().strip() == b.casefold().strip() != ""


def _lijkt(a: str, b: str) -> bool:
    na, nb = _norm(a), _norm(b)
    return bool(na and nb) and (na == nb or na.startswith(nb) or nb.startswith(na))


def album(con, album_id: int) -> dict:
    """{'genres': [...], 'jaar': int|None}; 30 dagen gecachet."""
    sleutel = f"dz-album:{album_id}"
    if (hit := db.cache_lees(con, sleutel)) is not None:
        return hit
    a = _get(f"{DEEZER}/album/{album_id}") or {}
    jaar = (a.get("release_date") or "")[:4]
    uit = {
        "genres": [g["name"] for g in (a.get("genres") or {}).get("data", [])],
        "jaar": int(jaar) if jaar.isdigit() and jaar != "0000" else None,
    }
    db.cache_zet(con, sleutel, uit, 30)
    return uit


def verwant(con, artiest_id: int) -> list[dict]:
    sleutel = f"dz-verwant:{artiest_id}"
    if (hit := db.cache_lees(con, sleutel)) is not None:
        return hit
    data = _get(f"{DEEZER}/artist/{artiest_id}/related", {"limit": 20}) or {}
    uit = [{"id": a["id"], "naam": a["name"], "foto": a.get("picture_medium", ""), "fans": a.get("nb_fan", 0)}
           for a in data.get("data", [])]
    db.cache_zet(con, sleutel, uit, 14)
    return uit


def top(con, artiest_id: int, n: int = 5) -> list[dict]:
    sleutel = f"dz-top:{artiest_id}:{n}"
    if (hit := db.cache_lees(con, sleutel)) is not None:
        return hit
    data = _get(f"{DEEZER}/artist/{artiest_id}/top", {"limit": n}) or {}
    uit = [{k: v for k, v in t.items() if k != "preview"} for t in data.get("data", [])]
    db.cache_zet(con, sleutel, uit, 14)
    return uit


# ---------- MusicBrainz ----------

def musicbrainz(con, isrc: str) -> dict:
    """Genres (opname, anders artiest), eerste uitgave, werk en componist via ISRC. 60 dagen gecachet.
    {'genres': [...], 'jaar': int|None, 'werk': str|None, 'componist': str|None, 'mbid_artiest': str|None}"""
    sleutel = f"mb-isrc:{isrc}"
    if (hit := db.cache_lees(con, sleutel)) is not None:
        return hit
    leeg = {"genres": [], "jaar": None, "werk": None, "componist": None, "mbid_artiest": None}
    data = _get(f"{MUSICBRAINZ}/isrc/{isrc}", {"fmt": "json"}) or {}
    opnames = data.get("recordings") or []
    if not opnames:
        db.cache_zet(con, sleutel, leeg, 30)
        return leeg
    rec = _get(f"{MUSICBRAINZ}/recording/{opnames[0]['id']}",
               {"fmt": "json", "inc": "artist-credits+genres+work-rels"}) or {}
    genres = _top_genres(rec.get("genres") or [])
    credits = rec.get("artist-credit") or []
    if len(genres) < 2 and credits:
        genres += [g for g in _top_genres((credits[0].get("artist") or {}).get("genres") or []) if g not in genres]
    jaar = (rec.get("first-release-date") or "")[:4]
    werk = next((r["work"] for r in rec.get("relations", []) if r.get("type") == "performance" and r.get("work")), None)
    componist = None
    if werk:
        w = _get(f"{MUSICBRAINZ}/work/{werk['id']}", {"fmt": "json", "inc": "artist-rels"}) or {}
        componist = next((r["artist"]["name"] for r in w.get("relations", [])
                          if r.get("type") == "composer" and r.get("artist")), None)
    uit = {
        "genres": genres[:6],
        "jaar": int(jaar) if jaar.isdigit() else None,
        "werk": werk["title"] if werk else None,
        "componist": componist,
        "mbid_artiest": (credits[0].get("artist") or {}).get("id") if credits else None,
    }
    db.cache_zet(con, sleutel, uit, 60)
    return uit


def _top_genres(gs: list[dict]) -> list[str]:
    """Genres met minstens een derde van de stemmen van de populairste."""
    if not gs:
        return []
    gs = sorted(gs, key=lambda g: -g.get("count", 0))
    drempel = max(1, gs[0].get("count", 0) / 3)
    return [g["name"] for g in gs if g.get("count", 0) >= drempel][:6]


# ---------- Last.fm (alleen met KN_LASTFM_KEY) ----------

def lastfm_kan() -> bool:
    from .config import get_settings

    return bool(get_settings().lastfm_key)


def _lastfm(methode: str, **params) -> dict | None:
    """Eén Last.fm-aanroep. None als het gevraagde niet bestaat (fout 6), BronFout bij andere fouten."""
    from .config import get_settings

    sleutel = get_settings().lastfm_key
    if not sleutel:
        raise BronFout("Last.fm staat uit: zet KN_LASTFM_KEY in .env.")
    try:
        data = _get(LASTFM, {"method": methode, "api_key": sleutel, "format": "json", **params})
    except BronFout as exc:
        if "HTTP 403" in str(exc):
            raise BronFout("Last.fm weigert de API-sleutel (KN_LASTFM_KEY).") from exc
        raise
    if isinstance(data, dict) and "error" in data:
        if data["error"] == 6:  # gebruiker, artiest of nummer bestaat niet
            return None
        if data["error"] == 17:  # gebruiker heeft de luistergeschiedenis afgeschermd
            raise BronFout("Dit Last.fm-account schermt de luistergeschiedenis af (Last.fm › Instellingen › Privacy).")
        raise BronFout(f"Last.fm: {data.get('message', 'fout')}")
    return data


def _lijstje(x) -> list:
    """Last.fm geeft één item als object en meer items als lijst."""
    if not x:
        return []
    return x if isinstance(x, list) else [x]


def lastfm_gebruiker(naam: str) -> dict | None:
    data = _lastfm("user.getinfo", user=naam)
    u = (data or {}).get("user")
    return {"naam": u.get("name", naam), "scrobbles": int(u.get("playcount") or 0)} if u else None


def _lastfm_nummer(t: dict) -> dict:
    artiest = t.get("artist") or {}
    album = t.get("album") or {}
    return {
        "titel": t.get("name", ""),
        "artiest": artiest.get("#text") or artiest.get("name") or "",
        "album": album.get("#text", "") if isinstance(album, dict) else "",
        "t": int((t.get("date") or {}).get("uts") or 0) or None,
    }


def lastfm_scrobbles(naam: str, vanaf: int | None = None, maximum_paginas: int = 2000):
    """Luistergeschiedenis, nieuwste eerst, per pagina van 200: levert (pagina, totaal, [nummers]).
    Het nummer dat nu speelt (nog zonder tijdstip) slaat Last.fm zelf over in de telling; wij ook."""
    pagina, totaal = 1, 1
    while pagina <= min(totaal, maximum_paginas):
        params = {"user": naam, "limit": 200, "page": pagina}
        if vanaf:
            params["from"] = vanaf + 1
        data = (_lastfm("user.getrecenttracks", **params) or {}).get("recenttracks") or {}
        totaal = int((data.get("@attr") or {}).get("totalPages") or 0)
        nummers = [n for n in map(_lastfm_nummer, _lijstje(data.get("track"))) if n["t"] and n["titel"]]
        yield pagina, totaal, nummers
        pagina += 1


def lastfm_loved(naam: str, maximum: int = 10000) -> list[dict]:
    uit, pagina, totaal = [], 1, 1
    while pagina <= totaal and len(uit) < maximum:
        data = (_lastfm("user.getlovedtracks", user=naam, limit=1000, page=pagina) or {}).get("lovedtracks") or {}
        totaal = int((data.get("@attr") or {}).get("totalPages") or 0)
        uit += [n for n in map(_lastfm_nummer, _lijstje(data.get("track"))) if n["titel"]]
        pagina += 1
    return uit[:maximum]


def lastfm_vergelijkbaar(con, artiest: str) -> list[dict]:
    """Vergelijkbare artiesten volgens Last.fm (op luistergedrag): [{'naam', 'match' 0..1}], 14 dagen gecachet."""
    sleutel = "lfm-verwant:" + hashlib.sha1(artiest.casefold().strip().encode()).hexdigest()
    if (hit := db.cache_lees(con, sleutel)) is not None:
        return hit
    data = _lastfm("artist.getsimilar", artist=artiest, autocorrect=1, limit=30) or {}
    uit = [{"naam": a.get("name", ""), "match": round(float(a.get("match") or 0), 4)}
           for a in _lijstje((data.get("similarartists") or {}).get("artist")) if a.get("name")]
    db.cache_zet(con, sleutel, uit, 14)
    return uit


def deezer_artiest(con, naam: str) -> dict | None:
    """Een artiestnaam (bv. van Last.fm) naar een Deezer-artiest: {'id', 'naam'} of None. 30 dagen gecachet."""
    sleutel = "dz-artiest-naam:" + hashlib.sha1(naam.casefold().strip().encode()).hexdigest()
    if (hit := db.cache_lees(con, sleutel)) is not None:
        return hit or None
    data = _get(f"{DEEZER}/search/artist", {"q": naam, "limit": 5}) or {}
    a = next((a for a in data.get("data", []) if zelfde_naam(a.get("name", ""), naam)), None)
    uit = {"id": a["id"], "naam": a["name"]} if a else {}
    db.cache_zet(con, sleutel, uit, 30)
    return uit or None
