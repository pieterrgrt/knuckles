"""Lesinhoud uit /content: leerpad.json (volgorde theorie), leerpad-<naam>.json (andere paden, bv. dj),
lessen/*.md (front matter + markdown),
oefeningen.json (niveaus voor gehoortraining), stijlen.json (stijlen, componisten, genres en de quiz). Opnieuw ingelezen zodra een bestand verandert,
dus na `git pull` hoeft er niets herstart te worden."""

from __future__ import annotations

import json
from pathlib import Path

_cache: dict = {"sleutel": None, "bundel": None}


def _front_matter(tekst: str) -> tuple[dict, str]:
    """Kopje tussen twee regels '---', met per regel `sleutel: waarde` (geen YAML: dubbele punten in de waarde
    mogen gewoon)."""
    if not tekst.startswith("---"):
        return {}, tekst
    _, kop, body = tekst.split("---", 2)
    velden: dict = {}
    for regel in kop.strip().splitlines():
        sleutel, _, waarde = regel.partition(":")
        if sleutel.strip():
            waarde = waarde.strip()
            velden[sleutel.strip()] = int(waarde) if waarde.isdigit() else waarde
    return velden, body.lstrip("\n")


def _stempel(root: Path) -> tuple:
    return tuple(sorted((str(p), p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()))


def bundel(root: Path) -> dict:
    sleutel = _stempel(root)
    if _cache["sleutel"] == sleutel:
        return _cache["bundel"]
    leerpad = json.loads((root / "leerpad.json").read_text("utf-8"))
    lessen = {}
    for p in sorted((root / "lessen").glob("*.md")):
        kop, body = _front_matter(p.read_text("utf-8"))
        slug = kop.get("slug") or p.stem.split("-", 1)[-1]
        lessen[slug] = {
            "slug": slug,
            "titel": kop.get("titel", slug),
            "samenvatting": kop.get("samenvatting", ""),
            "minuten": kop.get("minuten", 5),
            "oefening": kop.get("oefening"),
            "body": body,
        }
    paden = {"theorie": leerpad}
    for p in sorted(root.glob("leerpad-*.json")):
        paden[p.stem.removeprefix("leerpad-")] = json.loads(p.read_text("utf-8"))
    for naam, pad in paden.items():
        for hoofdstuk in pad["hoofdstukken"]:
            for slug in hoofdstuk["lessen"]:
                if slug not in lessen:
                    raise ValueError(f"leerpad '{naam}' noemt les '{slug}', maar die staat niet in content/lessen/")
    oefeningen = json.loads((root / "oefeningen.json").read_text("utf-8"))
    stijlen_pad = root / "stijlen.json"
    stijlen = json.loads(stijlen_pad.read_text("utf-8")) if stijlen_pad.exists() else {"knopen": [], "quiz": {}}
    ids = {n["id"] for n in stijlen["knopen"]}
    for n in stijlen["knopen"]:
        for i in n.get("invloeden", []) + n.get("mensen", []):
            if i not in ids:
                raise ValueError(f"stijlen.json: '{n['id']}' verwijst naar onbekende knoop '{i}'")
    versie = str(abs(hash(sleutel)) % 10**10)
    _cache.update(
        sleutel=sleutel,
        bundel={"versie": versie, "leerpad": leerpad, "paden": paden, "lessen": lessen, "oefeningen": oefeningen,
                "stijlen": stijlen},
    )
    return _cache["bundel"]
