# Voortgang

Bijgehouden zodat een nieuwe sessie zonder uitleg verder kan. Opdracht en eisen: zie de oorspronkelijke brief
(samengevat in `docs/haalbaarheid.md` en hieronder).

## Stand (1 november 2026)

**Live op https://knuckles.regoort.me** (container `knuckles-knuckles-1`, 127.0.0.1:8094, ±40 MB RAM).
Inloggen met hetzelfde wachtwoord als Wunderkammer; wie op regoort.me al is ingelogd (SSO-cookie) komt er direct in.

Gedaan:
- Haalbaarheidscheck → `docs/haalbaarheid.md` (Deezer zonder token, MusicBrainz/Wikidata/LRCLIB, audio-analyse).
- **Fase 2 (theorie, instrumenten, gehoortraining)** als eerste gebouwd, omdat Pieter de Deezer-kant later aanlevert:
  - 16 lessen in 6 hoofdstukken (`content/`), met interactieve blokken.
  - Schermen: Vandaag (dagdoel 30 punten, reeks, 14-dagengrafiek, oefening van de dag, volgende les), Leren,
    les, Oefenen (6 adaptieve oefeningen: intervallen, akkoordkwaliteit, notenlezen, toonladders/modi, progressies,
    cadensen), Instrument (akkoorden op klavier + gitaar, toonladders met notenbalk en trappen, kwintencirkel), Meer.
  - Offline: service worker + localStorage; voortgang synchroniseert per sleutel (nieuwste wint) met `/api/sync`.
- Docker, nginx + Let's Encrypt. Handmatig gestart met `docker compose up -d --build`.
- **Nog geen CI en geen autodeploy**: de gh-token op de server mist de `workflow`-scope, dus de workflow staat in
  `deploy/github-workflow-test.yml`. Na `gh auth refresh -s workflow` terugzetten naar `.github/workflows/test.yml`,
  pushen, en als CI groen is `sudo autodeploy-aan knuckles` (regel eerst toevoegen aan `/etc/autodeploy.conf`:
  `#knuckles|/home/claude/repos/knuckles|pieterrgrt/knuckles|http://127.0.0.1:8094/health`).
- App-iconen: `frontend/static/icon.svg` (house: een huis met de gevel als plaat); PNG's met `scripts/iconen.py`.

## Taal en DJ'en (1 november 2026, middag)

Op Pieters verzoek naar voren gehaald, vóór de Deezer-import.

- **Taal** (`/taal`): nummers zoeken via de publieke Deezer API, songtekst van LRCLIB (alleen in de SQLite-cache,
  30 dagen; `/api/get` faalt soms met 503, dan `/api/search`; fouten worden niet gecachet), taaldetectie lokaal met
  functiewoordenlijsten (`backend/app/taal.py`, it/fr/de/es/pt/en/nl), handmatig te corrigeren. Vertalen met Claude
  (`claude-opus-5-5`, effort low, structured output, server-side fallback aan), per regel vertaling + per woord lemma,
  betekenis en uitleg; gecachet per tekst en model; maandbudget `KN_LLM_BUDGET_USD` (standaard $5, ±$0,07 per nummer).
  Woorden aantikken en bewaren (in de voortgang: alleen lemma, betekenis en titel/artiest, nooit de tekstregel),
  exporteren als `knuckles-kaarten/1` (JSON), en naar Kalk sturen (`KN_KALK_TOKEN` = `WK_API_TOKEN`; alleen het lemma
  en ‘Uit het nummer … van …’ gaan mee, Kalk zoekt het op bij de volgende verwerking). Fragment afspelen met een verse
  preview-link en ‘Open in Deezer’.
- **DJ'en** (`/dj`): leerpad `content/leerpad-dj.json` met zes lessen (20–25), lesblok ```` ```track ````. Engine in
  `frontend/src/lib/dj/`: `arrangement.ts` (pure functie: wat klinkt er op zestiende n; opbouw per frase van 8 maten,
  bekken op de 1 van een frase, roffel in maat 8) en `deck.ts` (vooruitkijkende planner, pitch, nudge, 3-bands EQ,
  fader, crossfader). Mengtafel, Camelot-wiel, en vier oefeningen: tempo gelijkzetten op gehoor, de 1 vinden, op de
  frase inmixen (alle drie adaptief via `adaptief.ts`) en de Camelot-quiz (in het gewone oefenscherm).
- Navigatie nu: Vandaag · Theorie (Lessen/Oefenen/Instrument) · Taal · DJ · Meer.
- Setplanner wacht op de bibliotheek (toonsoort en tempo per nummer).

## Last.fm en deploy van fase 1–5 (14 november 2026)

- Fase 1–5 (commits van 2–3 november) stonden nog niet live: de container was van 1 november. Opnieuw gebouwd en
  gestart; de database krijgt de nieuwe tabellen vanzelf (`CREATE TABLE IF NOT EXISTS`).
- **Last.fm** als bron, alleen met `KN_LASTFM_KEY` in `.env` (gratis: https://www.last.fm/api/account/create).
  Zonder sleutel toont Muziek › Importeren hoe je hem aanzet.
  - Import (`bibliotheek.importeer_lastfm`): loved tracks → lijst "Loved (Last.fm)" (weegt als favorieten),
    scrobbles → luisterbeurten. Beide gaan via `import_rij`, de werker koppelt ze aan Deezer (op naam, Last.fm heeft
    geen ISRC). Een volgende import haalt alleen scrobbles na de laatste op (`instelling.lastfm_gebruiker.tot`).
  - Dubbele beurten: `voeg_luister` negeert hetzelfde nummer binnen 5 minuten, zodat de Deezer-export en
    Last.fm-scrobbles van dezelfde beurt niet dubbel tellen.
  - Aanbevelingen: naast Deezer `related` ook `artist.getSimilar` van Last.fm (match × gewicht van het zaad), via
    `/search/artist` naar een Deezer-artiest. Uitleg zegt welke bron het noemde. Valt Last.fm uit, dan gaat het door
    met alleen Deezer.
- Fase-6-werk (kaarten, `frontend/src/lib/kaarten.ts`, half af sinds 3 november) staat in `git stash` en is niet
  meegedeployd.

## Nog niet gedaan / volgende stappen

1. **SPEC.md** (datamodel, schermen, fases, acceptatiecriteria) schrijven en laten goedkeuren. De brief vroeg dat
   vóór de bouw; Pieter wilde eerst iets live om te testen.
2. **Deezer-export**: Pieter levert een voorbeeld aan in `/data/sample` (buiten git). Daarna importer + fase 1
   (bibliotheek, profiel, aanbevelingen met uitleg, preview-URL's vlak voor afspelen ophalen: ze verlopen na 15 min).
3. Fase 3: audio-analyse (essentia, alleen toonsoort + tempo + "onzeker"), koppeling theorie ↔ eigen nummers; taal.
4. Fase 4 stijlen/componisten + quiz, fase 5 DJ (twee decks op Web Audio), fase 6 export naar Wunderkammer.

## Bekende punten

- Akkoordspelling in de gehoortraining is pragmatisch (zwarte toetsen als mol); Ab-dim wordt "Ab B D", niet "Ab Cb Ebb".
- Klavier op het notenlees-scherm staat onderaan; op kleine schermen valt het deels achter de navigatiebalk als je
  niet scrolt.
