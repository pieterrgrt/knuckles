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
- App-iconen gegenereerd met `scripts/iconen.py` (Chicago-blauw, plaat, rood label met ster).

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
