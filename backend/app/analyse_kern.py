"""Analyse (fase 3), het pure deel: ruwe schattingen van essentia + Deezer samenvoegen tot toonsoort, tempo,
progressie en energie, mét een eerlijke zekerheid. Geen essentia nodig, dus volledig te testen.

Zekerheid (0–1) volgt docs/haalbaarheid.md: overeenstemming tussen methoden zegt veel, de eigen 'strength' van
essentia bijna niets. Onder 0,5 toont de app "onzeker" en gebruikt het profiel/de setplanner de waarde niet.
"""

from __future__ import annotations

from collections import Counter

NOTEN = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
ALIAS = {"Db": "C#", "D#": "Eb", "Gb": "F#", "G#": "Ab", "A#": "Bb", "Cb": "B", "Fb": "E", "E#": "F", "B#": "C"}


KRUIS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MOL = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
# Gebruikelijke namen van toonsoorten (minste voortekens)
TOON_MAJEUR = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
TOON_MINEUR = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "G#", "A", "Bb", "B"]
MOLTONEN = {("majeur", p) for p in (1, 3, 5, 8, 10)} | {("mineur", p) for p in (0, 2, 3, 5, 7, 10)}


def toonnaam(pc: int, modus: str) -> str:
    return (TOON_MAJEUR if modus == "majeur" else TOON_MINEUR)[pc]


def spel(label: str, toon: int, modus: str) -> str:
    """Akkoordnaam gespeld zoals in de toonsoort: in As groot heet C# 'Db'."""
    a = akkoord(label)
    if not a:
        return label
    namen = MOL if (modus, toon) in MOLTONEN else KRUIS
    return namen[a[0]] + ("m" if a[1] else "")


def noot(n: str) -> int:
    return NOTEN.index(ALIAS.get(n, n))


def _paar(k: tuple[str, str]) -> tuple[int, str]:
    return noot(k[0]), "mineur" if k[1].startswith("min") else "majeur"


def relatief(a: tuple[int, str], b: tuple[int, str]) -> bool:
    """Zelfde voortekening: C majeur en A mineur."""
    if a[1] == b[1]:
        return False
    maj, mol = (a, b) if a[1] == "majeur" else (b, a)
    return (maj[0] - mol[0]) % 12 == 3


def toonsoort(schattingen: list[tuple[str, str]]) -> dict:
    """[(grondtoon, 'major'|'minor'), …] van verschillende methoden (eerste = voorkeur, edma).
    → {'toon', 'modus', 'zeker', 'alt'}; alt is een tekst als 'A mineur' of None."""
    ks = [_paar(k) for k in schattingen if k and k[0]]
    if not ks:
        return {"toon": None, "modus": None, "zeker": 0.0, "alt": None}
    telling = Counter(ks)
    beste, n = telling.most_common(1)[0]
    if n < 2:
        beste = ks[0]
    andere = [k for k in ks if k != beste]
    alt = _naam(andere[0]) if andere else None
    if n == len(ks) and n >= 3:
        zeker = 0.9
    elif n >= 2:
        # de afwijkende is "bijna goed" (relatief of parallel): iets hoger dan een volledig andere toonsoort
        zeker = 0.65 if all(relatief(beste, k) or beste[0] == k[0] for k in andere) else 0.55
    else:
        verwant = [k for k in andere if relatief(beste, k) or beste[0] == k[0]]
        zeker = 0.35 if verwant else 0.15
    return {"toon": toonnaam(*beste), "modus": beste[1], "zeker": zeker, "alt": alt}


def _naam(k: tuple[int, str]) -> str:
    return f"{toonnaam(*k)} {k[1]}"


def tempo(essentia_bpm: float | None, zekerheid_essentia: float | None, deezer_bpm: float | None) -> dict:
    """→ {'tempo', 'alt', 'zeker'}. Halve/dubbele tempo's: de waarde tussen 70 en 150 voorop, de andere als alt
    ("~74 (of 148)")."""
    e = essentia_bpm if essentia_bpm and 40 <= essentia_bpm <= 250 else None
    d = deezer_bpm if deezer_bpm and 40 <= deezer_bpm <= 250 else None
    if not e and not d:
        return {"tempo": None, "alt": None, "zeker": 0.0}
    if e and d:
        if abs(e - d) / d <= 0.04:
            return {"tempo": round((e + d) / 2, 1), "alt": None, "zeker": 0.9}
        for f in (2, 0.5):
            if abs(e * f - d) / d <= 0.04:
                laag, hoog = sorted((e, d))
                voor, na = (laag, hoog) if laag >= 70 else (hoog, laag)
                return {"tempo": round(voor, 1), "alt": round(na, 1), "zeker": 0.5}
        return {"tempo": round(e, 1), "alt": round(d, 1), "zeker": 0.3}
    waarde = e or d
    z = 0.6 if (e and (zekerheid_essentia or 0) >= 3) else 0.45
    alt = None
    if waarde < 75:
        alt = round(waarde * 2, 1)
    elif waarde > 150:
        alt = round(waarde / 2, 1)
    return {"tempo": round(waarde, 1), "alt": alt, "zeker": z if not alt else min(z, 0.45)}


# ---------- akkoorden en progressie ----------

ROMEINS = ["I", "II", "III", "IV", "V", "VI", "VII"]
MAJEUR_TRAPPEN = [0, 2, 4, 5, 7, 9, 11]
MINEUR_TRAPPEN = [0, 2, 3, 5, 7, 8, 10]
# Drieklanken die bij de toonsoort passen (essentia herkent alleen majeur/mineur): (afstand tot de tonica, mineur?)
DIATONISCH = {
    "majeur": {(0, False), (2, True), (4, True), (5, False), (7, False), (9, True)},
    "mineur": {(0, True), (3, False), (5, True), (7, True), (7, False), (8, False), (10, False)},
}

# Bekende patronen → les. Rotaties tellen mee (vi–IV–I–V is dezelfde lus als I–V–vi–IV).
BEKEND = {
    ("I", "V", "vi", "IV"): ("de pop-progressie", "progressies"),
    ("i", "VI", "III", "VII"): ("de mineurvariant van de pop-progressie", "progressies"),
    ("i", "VII", "VI", "V"): ("de Andalusische cadens", "cadensen"),
    ("I", "vi", "IV", "V"): ("de jaren-vijftigprogressie", "progressies"),
    ("ii", "V", "I"): ("ii–V–I", "progressies"),
    ("I", "IV", "V"): ("I–IV–V", "progressies"),
    ("i", "iv", "v"): ("i–iv–v", "progressies"),
    ("i", "iv", "V"): ("i–iv–V", "progressies"),
    ("I", "V", "IV"): ("I–V–IV", "progressies"),
    ("vi", "IV", "I", "V"): ("de pop-progressie, begonnen op vi", "progressies"),
}


def akkoord(label: str) -> tuple[int, bool] | None:
    """'F#m' → (6, True); 'Bb' → (10, False)."""
    if not label or label in ("N", "_"):
        return None
    mineur = label.endswith("m")
    grond = label[:-1] if mineur else label
    try:
        return noot(grond), mineur
    except ValueError:
        return None


def trap(akk: tuple[int, bool], toon: int, modus: str) -> str | None:
    afstand = (akk[0] - toon) % 12
    if (afstand, akk[1]) not in DIATONISCH[modus]:
        return None
    trappen = MAJEUR_TRAPPEN if modus == "majeur" else MINEUR_TRAPPEN
    i = trappen.index(afstand) if afstand in trappen else None
    if i is None:
        return None
    r = ROMEINS[i]
    return r.lower() if akk[1] else r


def segmenten(per_tel: list[str], min_tellen: int = 2) -> list[tuple[str, int]]:
    """Akkoordwisselingen: (label, aantal tellen), ruis (korter dan `min_tellen`) eruit, gelijke buren samen."""
    ruw: list[list] = []
    for x in per_tel:
        if ruw and ruw[-1][0] == x:
            ruw[-1][1] += 1
        else:
            ruw.append([x, 1])
    uit: list[list] = []
    for label, n in ruw:
        if n < min_tellen or not akkoord(label):
            continue
        if uit and uit[-1][0] == label:
            uit[-1][1] += n
        else:
            uit.append([label, n])
    return [(a, b) for a, b in uit]


def _lussen(reeks: list[str], lengte: int) -> Counter:
    """Hoe vaak elk patroon van `lengte` verschillende opeenvolgende akkoorden voorkomt (zonder overlap)."""
    tel: Counter = Counter()
    i = 0
    gezien: dict[tuple, int] = {}
    while i + lengte <= len(reeks):
        p = tuple(reeks[i:i + lengte])
        if len(set(p)) == lengte and (p not in gezien or gezien[p] <= i - lengte):
            tel[p] += 1
            gezien[p] = i
        i += 1
    return tel


def _canoniek(p: tuple[str, ...]) -> tuple[str, ...]:
    """Rotatie die begint op de tonica (I/i), anders de eerste bekende rotatie, anders zoals gevonden."""
    rotaties = [p[i:] + p[:i] for i in range(len(p))]
    for r in rotaties:
        if r in BEKEND:
            return r
    for r in rotaties:
        if r[0] in ("I", "i"):
            return r
    return p


def progressie(per_tel: list[str], toon: str | None, modus: str | None, toon_zeker: float) -> dict:
    """→ {'progressie': 'i–VI–III–VII' | None, 'zeker', 'naam', 'les', 'akkoorden': [[label, trap, aandeel]]}"""
    leeg = {"progressie": None, "zeker": 0.0, "naam": None, "les": None, "akkoorden": []}
    if not per_tel or toon is None or modus is None:
        return leeg
    t = noot(toon)
    alle = Counter(x for x in per_tel if akkoord(x))
    totaal = sum(alle.values()) or 1
    meest = [[spel(lab, t, modus), trap(akkoord(lab), t, modus), round(n / totaal, 2)] for lab, n in alle.most_common(6)
             if n / totaal >= 0.08]
    if toon_zeker < 0.5:
        return leeg | {"akkoorden": meest}
    # alleen akkoorden die bij de toonsoort passen; daarna gelijke buren samenvoegen
    trappen = [(trap(akkoord(lab), t, modus), n) for lab, n in segmenten(per_tel)]
    passend = sum(n for x, n in trappen if x) / max(1, sum(n for _, n in trappen))
    reeks: list[str] = []
    for x, _ in trappen:
        if x and (not reeks or reeks[-1] != x):
            reeks.append(x)
    beste, beste_n, beste_len = None, 0, 0
    for lengte in (4, 3):
        for p, n in _lussen(reeks, lengte).most_common(3):
            if n > beste_n or (n == beste_n and lengte > beste_len):
                beste, beste_n, beste_len = p, n, lengte
    # een lus van vier mag twee keer voorkomen; een lus van drie moet drie keer terugkomen (anders is het toeval)
    if not beste or passend < 0.6 or beste_n < (2 if beste_len == 4 else 3):
        return leeg | {"akkoorden": meest}
    p = _canoniek(beste)
    zeker = (0.75 if beste_n >= 3 else 0.55) * min(1.0, toon_zeker / 0.65)
    naam, les = BEKEND.get(p, (None, None))
    return {"progressie": "–".join(p), "zeker": round(zeker, 2), "naam": naam, "les": les, "akkoorden": meest}


def energie(gain: float | None, bpm: float | None, ruw: dict) -> float | None:
    """Ruwe energiemaat 1–10 uit luidheid (Deezer-gain of essentia), tempo, aanslagen per seconde en helderheid."""
    delen, gewichten = [], []
    luid = gain if gain is not None else ruw.get("luidheid_db")
    if luid is not None:
        delen.append(min(1, max(0, (luid + 18) / 14)))  # -18 dB → 0, -4 dB → 1
        gewichten.append(0.35)
    if bpm:
        b = bpm if bpm <= 150 else bpm / 2 if bpm > 175 else bpm
        delen.append(min(1, max(0, (b - 60) / 80)))
        gewichten.append(0.25)
    if ruw.get("aanslagen") is not None:
        delen.append(min(1, ruw["aanslagen"] / 6))
        gewichten.append(0.25)
    if ruw.get("helderheid") is not None:
        delen.append(min(1, max(0, (ruw["helderheid"] - 800) / 2600)))
        gewichten.append(0.15)
    if not delen:
        return None
    w = sum(d * g for d, g in zip(delen, gewichten, strict=True)) / sum(gewichten)
    return round(1 + 9 * w, 1)


def combineer(ruw: dict, deezer_bpm: float | None, gain: float | None) -> dict:
    """Ruwe uitvoer van app.analyse → velden van de tabel `analyse`."""
    k = toonsoort([tuple(x[:2]) for x in ruw.get("toonsoorten", [])])
    tp = tempo(ruw.get("bpm"), ruw.get("bpm_zeker"), deezer_bpm)
    pr = progressie(ruw.get("akkoorden_per_tel", []), k["toon"], k["modus"], k["zeker"])
    return {
        "toon": k["toon"], "modus": k["modus"], "toon_zeker": k["zeker"], "toon_alt": k["alt"],
        "tempo": tp["tempo"], "tempo_alt": tp["alt"], "tempo_zeker": tp["zeker"],
        "akkoorden": pr["akkoorden"], "progressie": pr["progressie"], "progressie_zeker": pr["zeker"],
        "progressie_naam": pr["naam"], "progressie_les": pr["les"],
        "energie": energie(gain, tp["tempo"], ruw),
    }
