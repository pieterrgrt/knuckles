# Knuckles: specificatie

Achteraf vastgelegd (2 november 2026). Fase 2, Taal en de DJ-lessen stonden al live; Pieter vroeg de overige fases
door te bouwen zonder tussentijds akkoord. Deze spec beschrijft de hele app zoals hij nu bedoeld is.
Haalbaarheid en meetresultaten: `docs/haalbaarheid.md`.

## Uitgangspunten

- Eén gebruiker (Pieter). Persoonlijke data (bibliotheek, export, voortgang) alleen in `data/` op de server.
- Geen Deezer-login. Bronnen: de AVG-export (upload), een openbaar Deezer-profiel (gebruikers-ID), de publieke
  Deezer API, MusicBrainz, Wikidata (later), LRCLIB, en audio-analyse van previews.
- Previews worden nooit bewaard: de link is 15 minuten geldig en wordt vlak voor het afspelen opgehaald. Voor analyse
  komt de mp3 in een tijdelijk bestand dat direct na analyse wordt verwijderd.
- Songteksten staan alleen in de cache-tabel (30 dagen) en verlaten de app niet. Van een nummer bewaren we alleen
  de gedetecteerde taal.
- Licht: één container, ±60 MB in rust. Audio-analyse draait in een kortlevend subproces (piek ±170 MB).
- Lesinhoud, stijlen en quizzen staan in `content/`, los van de code, en zijn zelf geschreven.

## Datamodel (SQLite, `data/knuckles.db`)

Bestaand: `voortgang` (sync per sleutel), `cache` (externe bronnen met vervaldatum), `llm_gebruik`.

Nieuw (fase 1 en 3):

| Tabel | Velden (belangrijkste) | Doel |
|---|---|---|
| `artiest` | `id` (Deezer), `naam`, `foto`, `mbid`, `genres` (JSON), `verwant_t` | Artiesten uit bibliotheek en aanbevelingen |
| `track` | `id` (Deezer), `isrc`, `titel`, `artiest_id`, `artiest`, `album_id`, `album`, `hoes`, `duur`, `jaar`, `rank`, `dz_bpm`, `gain`, `dz_genres`, `mb_genres`, `componist`, `werk`, `taal`, `taal_bron`, `taal_zeker`, `instrumentaal`, `verrijkt` | Alle nummers: bibliotheek én kandidaten |
| `analyse` | `track_id`, `status` (`klaar`/`geen-preview`/`fout`/`uit`), `toon`, `modus`, `toon_zeker` (0–1), `toon_alt`, `tempo`, `tempo_alt`, `tempo_zeker`, `akkoorden` (JSON), `progressie`, `progressie_zeker`, `energie`, `t` | Audio-analyse per nummer |
| `lijst` | `id`, `naam`, `bron` (`favorieten`/`afspeellijst`/`export`), `extern_id` | Favorieten en afspeellijsten |
| `in_lijst` | `lijst_id`, `track_id`, `toegevoegd` | Lidmaatschap |
| `luister` | `track_id`, `t` (unix), `platform` | Luistergeschiedenis (alleen uit de export) |
| `import_rij` | `id`, `isrc`, `titel`, `artiest`, `album`, `track_id`, `status` | Exportregels die nog aan een Deezer-track gekoppeld moeten worden |
| `oordeel` | `track_id`, `artiest_id`, `soort` (`like`/`skip`), `t` | Feedback op aanbevelingen |
| `kandidaat` | `track_id`, `score`, `redenen` (JSON), `t` | Laatst berekende aanbevelingen |
| `instelling` | `sleutel`, `waarde` | O.a. Deezer-gebruikers-ID, laatste import |

Een nummer hoort bij de bibliotheek als het in een lijst staat of in de luistergeschiedenis voorkomt.

## Achtergrondwerk

Eén thread in het API-proces (`app/werker.py`), in deze volgorde, met eigen tempo per bron:

1. Exportregels koppelen: ISRC → `track/isrc:…`, anders zoeken op artiest + titel (Deezer ≤ 8/s).
2. Verrijken per nummer: Deezer-track (bpm, gain, ISRC, datum) en album (genres), MusicBrainz via ISRC
   (genres/tags, eerste uitgave, werk en componist; ≤ 1/s), taal via LRCLIB + lokale detectie.
3. Analyse van de preview in een subproces (`python -m app.analyse`), alleen als essentia er is.
4. Aanbevelingen herberekenen als de bibliotheek of de oordelen veranderden.

Bibliotheeknummers gaan voor kandidaten. Status en voortgang: `GET /api/bibliotheek/status`.

## Analyse (fase 3)

- Toonsoort: drie essentia-profielen (`edma`, `bgate`, `krumhansl`). Zekerheid = mate van overeenstemming:
  3/3 → zeker, 2/3 → waarschijnlijk (de afwijkende als alternatief), anders onzeker (alleen grondtoon of niets).
- Tempo: essentia `RhythmExtractor2013` en Deezer-bpm. Eens (±4 %) → zeker. Factor 2 of ½ → "~74 (of 148)".
- Akkoorden: HPCP + `ChordsDetection`, beat-synchroon, beperkt tot drieklanken die bij de toonsoort passen.
  Een progressie (trappen, bv. i–VI–III–VII) wordt alleen getoond als een patroon van 3–4 akkoorden minstens
  drie keer terugkomt en de toonsoort niet onzeker is. Anders: "meest voorkomende akkoorden" of niets.
- Energie: gain + tempo + spectrale dichtheid → 1–10 (voor de setplanner).

## Aanbevelingen (fase 1)

- Zaden: artiesten in de bibliotheek, gewogen naar luisterbeurten, favorieten en likes; skips trekken af.
- Kandidaten: `artist/{id}/related` van de sterkste zaden → `artist/{id}/top`. Bekende nummers en geskipte
  artiesten vallen af.
- Score: som over zaden van gewicht × (1 / rang in "verwant"), plus genreovereenkomst met het profiel,
  plus populariteit (zacht). Uitleg per aanbeveling: welke artiesten, welke genres, en waarom het past
  (bv. "verwant aan Justice en Cassius, die je 41× hoorde; french house staat in je top 3").
- Filters: taal, genre, tijdperk (decennium), toonsoort (Camelot) en tempo. Toonsoort/tempo zijn pas bekend na
  analyse; filteren daarop toont alleen geanalyseerde kandidaten (met teller hoeveel er nog wachten).
- Like → artiest wordt zaad, nummer naar lijst "Knuckles: likes". Skip → nummer weg, artiest weegt minder.

## Schermen

Navigatie: **Vandaag · Muziek · Theorie · Taal · DJ · Meer**.

- **Muziek**: Bibliotheek (zoeken, filteren op lijst/taal/genre/toonsoort/tempo), Ontdek (aanbevelingen met
  filters, fragment, like/skip, open in Deezer), Profiel (top-genres, talen, luistermomenten als heatmap,
  toonsoorten en tempo's), Importeren (export uploaden, Deezer-ID instellen, status van het achtergrondwerk).
- **Nummer** (`/muziek/[id]`): metadata, fragment, toonsoort/tempo/progressie met onzekerheid, de progressie
  afspelen en zien op het klavier, link naar de bijbehorende les; taal en tekst (naar Taal).
- **Theorie**: Lessen, Oefenen, Instrument, **Stijlen** (tijdlijn/stamboom, kaart, per stijl/componist een pagina,
  herkenningsquiz).
- **Taal**: zoals nu, plus "Mijn nummers" uit de bibliotheek per taal.
- **DJ**: Leren, Mengtafel, Camelot, **Setplanner** (uit de bibliotheek; export als tekst, CSV en M3U).
- **Meer**: cijfers, **Kaarten** (export naar Wunderkammer), vertaalbudget, account.

## Stijlen en quiz (fase 4)

`content/stijlen.json`: knopen (`periode`, `genre`, `componist`/`artiest`) met jaren, plaats (lat/lon), invloeden,
kenmerken (instrumenten, harmonie, ritme, productie), "let op", korte context en luistervoorbeelden
(Deezer-ID vastgepind na controle; vrije zoekterm als terugval). `content/quiz.json`: niveaus van grote contrasten
naar fijne onderscheidingen, elk met de opties die meedoen. Quiz: fragment blind afspelen, vier opties, daarna
uitleg uit de kenmerken van de goede én van de gekozen optie. Adaptief zoals de gehoortraining.

## Setplanner (fase 5)

Pure functie (`frontend/src/lib/setplanner.ts`): kies uit een selectie (lijst of filter) een volgorde die een
energieboog volgt (opbouw, piek, afbouw), met per overgang een kosten-som van Camelot-afstand (0 = zelfde of
±1 of relatief), tempoverschil (dubbel/half telt als dichtbij) en energiesprong. Greedy met vooruitkijken.
Uitleg per overgang ("8A → 9A: een stap op het wiel; 124 → 126 bpm"). Export: platte tekst, CSV, M3U met
Deezer-links. Mixxx-export later.

## Kaarten (fase 6)

Formaat `knuckles-kaarten/1` (`docs/kaarten.md`): `{formaat, gemaakt, items: [...]}`, waarbij elk item direct past op
`POST /api/inbox/import` van Wunderkammer (`text`, `note`, `id`, `lang`, `meta`). Soorten: woord, interval, akkoord,
toonladder/modus, progressie, cadens, stijl, componist. Alleen wat je geleerd hebt: afgeronde lessen, oefeningen
met niveau ≥ 2, bezochte of gequizde stijlen, bewaarde woorden. Downloaden kan altijd; doorsturen naar
Wunderkammer als `KN_KALK_TOKEN` gezet is (zelfde token, domein `muziek`; woorden gaan als voorheen naar Kalk).

## Acceptatiecriteria

1. Een Deezer-ID invullen importeert favorieten en openbare afspeellijsten; een export (.xlsx, .csv of .zip)
   uploaden importeert favorieten en luistergeschiedenis. Opnieuw importeren dupliceert niets.
2. Na het achtergrondwerk heeft elk gekoppeld nummer genres en (waar te vinden) een taal; het profiel toont
   top-genres, talen, toonsoorten, tempo's en (met export) luistermomenten.
3. Ontdek geeft aanbevelingen met een zin uitleg per nummer, filterbaar op taal/genre/decennium/toonsoort/tempo;
   like en skip veranderen de volgende lijst. Fragment speelt af met een verse link.
4. Een geanalyseerd nummer toont toonsoort, tempo en eventueel progressie in trappen, met "onzeker" waar de
   methoden het oneens zijn; de progressie is af te spelen.
5. Taal toont alle bibliotheeknummers per gedetecteerde taal.
6. Stijlen: tijdlijn met invloeden, kaart, detailpagina's met voorbeelden; quiz met uitleg en adaptieve niveaus.
7. Setplanner maakt uit ≥ 3 geanalyseerde nummers een volgorde met uitleg en exporteert die.
8. Kaarten-export levert geldig `knuckles-kaarten/1` met alleen geleerde onderdelen.
9. Tests (pytest, vitest, svelte-check) groen; container blijft onder 512 MB.
