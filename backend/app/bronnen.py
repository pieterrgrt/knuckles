"""Externe bronnen zonder sleutel: de publieke Deezer API en LRCLIB. Alles gaat via de cache in SQLite.

- Deezer-metadata: 7 dagen. Preview-links zijn ondertekend en verlopen na 15 minuten (zie docs/haalbaarheid.md),
  dus `track()` haalt ze altijd vers op en de cache bewaart ze niet.
- Songteksten (LRCLIB): 30 dagen, alleen in de cache. Ze verlaten Knuckles niet.
"""

from __future__ import annotations

import hashlib
import time

import httpx

from . import db

UA = "Knuckles/0.2 (persoonlijke app; https://knuckles.regoort.me)"
DEEZER = "https://api.deezer.com"
LRCLIB = "https://lrclib.net/api"


class BronFout(Exception):
    pass


def _get(url: str, params: dict | None = None) -> dict | list | None:
    for poging in range(3):  # LRCLIB geeft af en toe een 503: twee keer opnieuw, met een korte pauze
        try:
            r = httpx.get(url, params=params, headers={"User-Agent": UA}, timeout=12)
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
