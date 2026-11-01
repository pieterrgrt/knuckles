# Haalbaarheidscheck Knuckles (1 november 2026)

Gemeten met echte calls. Scripts: `scripts/haalbaarheid/`. Ruwe uitkomsten staan in `data/probe_*.json`
(niet in git). Previews zijn alleen in een tijdelijke map gezet en na analyse meteen verwijderd.

## 1. Publieke Deezer API zonder token

| Wat | Uitkomst |
|---|---|
| Zoeken, track, album, artiest, genres | Werkt. ISRC bij 40/40 tracks. |
| `track/isrc:<ISRC>` | Werkt: van ISRC direct naar een Deezer-track. |
| Preview (30 s) | 40/40 tracks. MP3 128 kbps, ~480 KB. **De URL is ondertekend en verloopt na 15 min** (`exp=`, hmac; aanpassen geeft 403). Dus nooit opslaan: vlak voor het afspelen opnieuw ophalen via `track/{id}`. |
| `bpm` | 25/40 gevuld (63 %). Van de nummers met een bekend tempo 13/22 exact; met halve/dubbele tempo's meegerekend 20/22. Vaak verdubbeld (HUMBLE. 150, Superstition 201) of onzin bij rubato (Ne me quitte pas 140). |
| `gain` | Altijd aanwezig (loudness in dB): bruikbaar als ruwe energiemaat. |
| Albumgenres | 37/40, maar grof (26 Deezer-genres) en soms fout (Muddy Waters en Aretha als "Pop"). |
| `artist/{id}/related` | Werkt. |
| `user/{id}/playlists`, `user/{id}/tracks` | **Werken zonder token als het profiel openbaar is.** Favorieten en openbare afspeellijsten zijn dus live te lezen met alleen een gebruikers-ID. |
| `user/{id}/history`, `flow`, `user/me` | Vragen om een token. Geschiedenis kan alleen uit de export komen. |
| Zoeken op klassiek | Zwak: "Beethoven Symphony 5" geeft een 8-bitversie, "Chopin Nocturne" een babyversie. Klassiek moet je via MusicBrainz-werk + uitvoerder zoeken, niet op vrije tekst. |
| Rate limit | Officieel 50 verzoeken per 5 s. 60 snelle verzoeken achter elkaar gingen goed. |

## 2. MusicBrainz, Wikidata, LRCLIB

- MusicBrainz `isrc/<ISRC>` → recording → `inc=genres+tags+artist-rels+work-rels`: fijne genres
  (french house, big beat …), producers, werken met componist. Artiest → Wikidata-link. Limiet 1 verzoek/s:
  5.000 tracks verrijken duurt een paar uur. Dat moet dus als achtergrondtaak.
- Wikidata EntityData: korte beschrijvingen in nl/de/it/fr/es en genreclaims (P136).
- LRCLIB `api/get?artist_name&track_name`: werkt zonder sleutel en gaf de tekst van "Se telefonando" (Mina).

## 3. Audio-analyse op previews (essentia 2.1b6, librosa 1.0)

Testset: 38 nummers waarvan de toonsoort algemeen bekend is (pop, rock, soul, jazz, klassiek). De referenties
komen uit mijn eigen kennis, niet uit een gecontroleerde dataset. Neem de getallen als indicatie.

**Toonsoort** (exact goed / MIREX-score, waarbij kwint, relatieve en parallelle toonsoort deels meetellen):

| Methode | Exact | MIREX |
|---|---|---|
| essentia `edma`-profiel | 26/38 (68 %) | 0,76 |
| essentia `bgate` | 25/38 | 0,74 |
| librosa chroma + Krumhansl | 23/38 | 0,72 |
| essentia `temperley` | 21/38 | 0,68 |

- Van de fouten is de helft "bijna goed": relatieve toonsoort (Wonderwall A vs F#m), kwint, of mineur/majeur
  op dezelfde grondtoon (Lose Yourself D vs Dm).
- Een deel van de fouten komt niet van het algoritme. Soms gaf de zoekopdracht een andere opname (Mondscheinsonate
  als getransponeerde cover, Chopin als babyversie). Soms viel de preview in een ander deel van het stuk
  (Eine kleine Nachtmusik: fragment uit het tweede thema in D).
- **Betrouwbaarheid is te meten via overeenstemming.** Als drie methoden het eens zijn (18/38), klopt de grondtoon
  vrijwel altijd: 15 exact, 3 relatief/parallel. De eigen "strength" van essentia zegt bijna niets.

**Tempo** (27 nummers met een bekend tempo):

| Bron | Exact ±4 % | Incl. halve/dubbele tempo's |
|---|---|---|
| essentia RhythmExtractor2013 | 17/27 | 25/27 |
| librosa beat_track | 15/27 | 25/27 |
| Deezer `bpm` | 13/22 | 20/22 |

Het tempoveld is meestal goed, maar de octaaf is onzeker: trage ballads worden verdubbeld (Let It Be 145,
Hey Jude 148). Tonen als "~74 (of 148)" als de bronnen verschillen.

**Akkoorden** (essentia HPCP + ChordsDetection, alleen majeur/mineur):

- Synthese (waarheid exact bekend): I–V–vi–IV, ii–V–I, i–VI–III–VII foutloos. Andalusische cadens met één
  spookakkoord. Septiemakkoorden worden als drieklank herkend.
- Echte previews: de hoofdakkoorden zitten erin, maar met veel ruis. Stand by Me → `A F#m D E` zit erin,
  plus F#, G, Em. Let It Be: C, G, Am, F allemaal aanwezig. Despacito: Bm G D A goed herkend.
  Billie Jean: rommelig. Hit the Road Jack: grondtoon Ab-mineur goed (de opname staat in Ab-mineur), maar
  de neergaande lijn half gemist.
- Conclusie: geen akkoordenschema per maat. Wel haalbaar: "meest voorkomende akkoorden" en een herhalend
  patroon als trappen (i–VI–III–VII). Dat werkt na beat-synchroon middelen, beperken tot akkoorden die passen
  bij de geschatte toonsoort, en alleen tonen als het patroon in de preview duidelijk terugkomt. Anders
  "onzeker". Septiemen en bas-omkeringen buiten bereik.

**Kosten**: ~0,5–1 s CPU per preview voor één toonsoort- plus één tempomethode. Piek-RSS 172 MB.
Alleen essentia (zonder librosa → geen numba/llvmlite, 170 MB) houdt de image klein.

## 4. Deezer-export

`/data/sample` bestaat niet, en er staat nergens op de machine een Deezer-export. Nog niet gecontroleerd.
Voor zover ik weet is de AVG-export van Deezer een `.xlsx` met tabbladen voor o.a. luistergeschiedenis
(titel, artiest, ISRC, album, duur, platform, datum) en favorieten. Dat moet ik met het echte bestand
nakijken voordat ik de importer ontwerp.
