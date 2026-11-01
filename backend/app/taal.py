"""Taal: detectie van de taal van een songtekst, vertaling met Claude, en woorden doorsturen naar Kalk.

Detectie is lokaal (geen API): per taal een lijst veelvoorkomende functiewoorden; de taal met het grootste
aandeel wint. Werkt goed vanaf een paar regels tekst; zekerheid = hoe ver de winnaar voor ligt.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter

import httpx

from . import db

TALEN = {
    "it": "Italiaans", "fr": "Frans", "de": "Duits", "es": "Spaans", "pt": "Portugees", "en": "Engels",
    "nl": "Nederlands",
}

# Kleine, onderscheidende woorden. Woorden die in meerdere talen veel voorkomen (a, de, la, en …) staan in
# elke taal waar ze horen; het aandeel per taal beslist.
STOPWOORDEN: dict[str, set[str]] = {
    "it": set(["il", "lo", "la", "gli", "le", "un", "una", "di", "che", "non", "è", "e", "per", "con", "mi", "ti", "si", "ci", "sono", "sei", "come", "ma", "più", "anche", "io", "tu", "lui", "lei", "noi", "voi", "del", "della", "nel", "nella", "questo", "questa", "quando", "ancora", "sempre", "mio", "mia", "tuo", "tua", "cosa", "perché", "solo", "poi", "ho", "hai", "ha", "c'", "l'", "dell'", "un'", "amore", "cuore", "niente", "tutto"]),
    "fr": set(["le", "la", "les", "un", "une", "de", "des", "du", "et", "est", "je", "tu", "il", "elle", "nous", "vous", "ils", "que", "qui", "ne", "pas", "pour", "dans", "sur", "avec", "mon", "ma", "mes", "ton", "ta", "tes", "son", "sa", "ce", "cette", "c'", "j'", "l'", "d'", "n'", "qu'", "m'", "t'", "s'", "au", "aux", "mais", "où", "plus", "tout", "comme", "moi", "toi", "suis", "es", "sont", "fait", "jamais", "rien", "amour", "coeur"]),
    "de": set(["der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "und", "ist", "ich", "du", "er", "sie", "es", "wir", "ihr", "nicht", "mit", "auf", "für", "zu", "von", "im", "in", "dich", "mich", "mir", "dir", "sich", "nur", "noch", "auch", "wie", "was", "wenn", "aber", "so", "mein", "dein", "bin", "bist", "sind", "kein", "keine", "immer", "nie", "liebe", "herz"]),
    "es": set(["el", "la", "los", "las", "un", "una", "de", "del", "que", "y", "es", "en", "por", "para", "con", "no", "me", "te", "se", "mi", "tu", "yo", "él", "ella", "lo", "le", "les", "como", "más", "pero", "cuando", "porque", "todo", "nada", "siempre", "nunca", "soy", "eres", "estoy", "está", "amor", "corazón", "quiero"]),
    "pt": set(["o", "a", "os", "as", "um", "uma", "de", "do", "da", "dos", "das", "que", "e", "é", "em", "no", "na", "por", "para", "com", "não", "me", "te", "se", "meu", "minha", "você", "eu", "ele", "ela", "mais", "mas", "quando", "porque", "tudo", "nada", "sempre", "nunca", "sou", "estou", "está", "amor", "coração", "quero", "vou"]),
    "en": set(["the", "a", "an", "and", "is", "are", "i", "you", "he", "she", "it", "we", "they", "not", "to", "of", "in", "on", "for", "with", "my", "your", "me", "be", "was", "were", "this", "that", "what", "when", "but", "so", "all", "just", "love", "baby", "oh", "yeah", "don't", "i'm", "it's", "can't", "know"]),
    "nl": set(["de", "het", "een", "en", "is", "ik", "je", "jij", "hij", "zij", "we", "wij", "niet", "van", "in", "op", "voor", "met", "mijn", "jouw", "me", "te", "dat", "wat", "als", "maar", "zo", "nog", "ook", "wel", "niks", "alles", "altijd", "nooit", "liefde", "hart", "ben", "bent"]),
}

WOORD = re.compile(r"[a-zà-öø-ÿœæ]+'?", re.IGNORECASE)


def woorden(tekst: str) -> list[str]:
    return [w.lower() for w in WOORD.findall(tekst.replace("’", "'"))]


def detecteer(tekst: str) -> dict:
    """{'taal': code | None, 'zekerheid': 0..1, 'scores': {code: aandeel}}."""
    ws = woorden(tekst)
    if len(ws) < 8:
        return {"taal": None, "zekerheid": 0.0, "scores": {}}
    telling = Counter(ws)
    totaal = sum(telling.values())
    scores = {t: sum(n for w, n in telling.items() if w in lijst) / totaal for t, lijst in STOPWOORDEN.items()}
    volgorde = sorted(scores, key=scores.get, reverse=True)
    beste, tweede = volgorde[0], volgorde[1]
    if scores[beste] < 0.08:
        return {"taal": None, "zekerheid": 0.0, "scores": scores}
    marge = (scores[beste] - scores[tweede]) / scores[beste]
    return {"taal": beste, "zekerheid": round(min(1.0, marge * 2), 2), "scores": {k: round(v, 3) for k, v in scores.items()}}


def regels(tekst: str) -> list[str]:
    """Niet-lege regels; die worden genummerd vertaald."""
    return [r.strip() for r in tekst.splitlines() if r.strip()]


# ---------- vertalen met Claude ----------

# $ per miljoen tokens (in, uit); onbekend model → voorzichtig hoog.
PRIJZEN = {"claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0), "claude-haiku-5-5": (0.10, 0.50)}

SYSTEEM = """Je vertaalt songteksten naar het Nederlands voor iemand die de brontaal aan het leren is.
Je krijgt genummerde regels. Geef voor elke regel, in dezelfde volgorde en met hetzelfde nummer:
- `vertaling`: een natuurlijke Nederlandse vertaling die dicht bij de betekenis blijft (geen vrije hertaling,
  geen rijm). Laat namen en uitroepen staan.
- `woorden`: de woorden uit die regel die een leerder kan willen opzoeken: alle inhoudswoorden en lastige
  functiewoorden, vervoegingen en samentrekkingen. Laat lidwoorden en heel basale woorden weg. Per woord:
  `woord` precies zoals het in de regel staat, `lemma` (infinitief, enkelvoud, mannelijk enkelvoud; bij een
  zelfstandig naamwoord met lidwoord, bv. "il cuore", "die Nacht"), `betekenis` (kort, Nederlands, de betekenis
  in deze regel), `uitleg` (leeg, of één korte zin over vervoeging, uitdrukking of spreektaal).
Regels in een andere taal dan de brontaal vertaal je ook. Regels die al Nederlands zijn: vertaling = regel, geen woorden.
Voeg geen commentaar toe buiten het JSON-antwoord."""

SCHEMA = {
    "type": "object",
    "properties": {
        "regels": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "nr": {"type": "integer"},
                    "vertaling": {"type": "string"},
                    "woorden": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "woord": {"type": "string"},
                                "lemma": {"type": "string"},
                                "betekenis": {"type": "string"},
                                "uitleg": {"type": "string"},
                            },
                            "required": ["woord", "lemma", "betekenis", "uitleg"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["nr", "vertaling", "woorden"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["regels"],
    "additionalProperties": False,
}


class VertaalFout(Exception):
    pass


def maand_uitgaven(con) -> float:
    begin = time.time() - 30 * 86400
    return con.execute("SELECT COALESCE(SUM(kosten), 0) FROM llm_gebruik WHERE t >= ?", (begin,)).fetchone()[0]


def vertaling_sleutel(model: str, tekst: str) -> str:
    return "vertaling:" + hashlib.sha256((model + "\n" + tekst).encode()).hexdigest()


def vertaal(con, s, meta: dict, tekst: str, taal: str | None) -> dict:
    """{'regels': [{'tekst', 'vertaling', 'woorden': [...]}], 'model'}; gecachet per tekst en model."""
    rs = regels(tekst)
    sleutel = vertaling_sleutel(s.claude_model, tekst)
    if (hit := db.cache_lees(con, sleutel)) is not None:
        return hit
    if not s.anthropic_api_key:
        raise VertaalFout("Vertalen staat uit: er is geen ANTHROPIC_API_KEY ingesteld.")
    if maand_uitgaven(con) >= s.llm_budget_usd:
        raise VertaalFout(f"Het vertaalbudget van ${s.llm_budget_usd:.2f} per 30 dagen is op.")

    import anthropic

    client = anthropic.Anthropic(api_key=s.anthropic_api_key, timeout=180, max_retries=2)
    bron = TALEN.get(taal or "", "onbekend (bepaal het zelf)")
    invoer = f"Nummer: {meta['titel']} – {meta['artiest']}\nBrontaal: {bron}\n\n" + "\n".join(
        f"{i + 1}. {r}" for i, r in enumerate(rs)
    )
    try:
        msg = client.beta.messages.create(
            model=s.claude_model,
            max_tokens=32000,
            system=SYSTEEM,
            messages=[{"role": "user", "content": invoer}],
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.RateLimitError as exc:
        raise VertaalFout("Claude is even overbelast; probeer het zo opnieuw.") from exc
    except anthropic.APIConnectionError as exc:
        raise VertaalFout("Geen verbinding met Claude.") from exc
    except anthropic.APIStatusError as exc:
        raise VertaalFout(f"Claude gaf een fout ({exc.status_code}).") from exc

    pin, puit = PRIJZEN.get(msg.model, PRIJZEN.get(s.claude_model, (10.0, 50.0)))
    kosten = (msg.usage.input_tokens * pin + msg.usage.output_tokens * puit) / 1e6
    con.execute(
        "INSERT INTO llm_gebruik (t, doel, model, tin, tuit, kosten) VALUES (?, 'vertaling', ?, ?, ?, ?)",
        (int(time.time()), msg.model, msg.usage.input_tokens, msg.usage.output_tokens, kosten),
    )
    if msg.stop_reason == "refusal":
        raise VertaalFout("Claude wilde deze tekst niet vertalen.")
    if msg.stop_reason == "max_tokens":
        raise VertaalFout("De tekst is te lang om in één keer te vertalen.")
    tekstblok = next((b.text for b in msg.content if b.type == "text"), "")
    try:
        data = json.loads(tekstblok)
    except json.JSONDecodeError as exc:
        raise VertaalFout("Het antwoord van Claude was geen geldige JSON.") from exc

    per_nr = {r.get("nr"): r for r in data.get("regels", [])}
    uit = {
        "model": msg.model,
        "regels": [
            {
                "tekst": r,
                "vertaling": (per_nr.get(i + 1) or {}).get("vertaling", ""),
                "woorden": (per_nr.get(i + 1) or {}).get("woorden", []),
            }
            for i, r in enumerate(rs)
        ],
    }
    db.cache_zet(con, sleutel, uit, 30)
    return uit


# ---------- Kalk (Calque in Wunderkammer) ----------

def naar_kalk(s, woord: dict) -> dict:
    """Eén woord naar Kalk. Alleen het lemma, de taal en een verwijzing naar het nummer; de songtekst zelf gaat niet
    mee (die blijft in Knuckles). Kalk zoekt het woord op bij de volgende verwerking."""
    if len(s.kalk_token) < 24:
        raise VertaalFout("Kalk is niet gekoppeld: zet KN_KALK_TOKEN (de WK_API_TOKEN van Wunderkammer).")
    context = f"Uit het nummer ‘{woord.get('titel', '')}’ van {woord.get('artiest', '')}".strip()
    if woord.get("betekenis"):
        context += f"; betekenis daar: {woord['betekenis']}"
    try:
        r = httpx.post(
            s.kalk_url,
            json={"invoer": woord["lemma"] or woord["woord"], "taal": woord.get("taal"), "context": context},
            headers={"Authorization": f"Bearer {s.kalk_token}"},
            timeout=20,
        )
    except httpx.HTTPError as exc:
        raise VertaalFout(f"Kalk is niet bereikbaar: {exc}") from exc
    if r.status_code >= 400:
        raise VertaalFout(f"Kalk weigerde het woord (HTTP {r.status_code}).")
    return r.json()
