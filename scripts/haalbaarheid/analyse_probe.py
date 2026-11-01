"""Haalbaarheid: toonsoort en tempo schatten op previews van 30 s.

Previews worden alleen in een tijdelijke map gezet en na analyse direct verwijderd.
Referentiewaarden: algemeen bekende toonsoort/tempo van de studio-opname (eigen kennis);
bij twijfel staat het nummer er niet in.
"""
import json, os, sys, tempfile, time, urllib.parse, urllib.request
import numpy as np
import essentia.standard as es
import librosa

NOTES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
ALIAS = {"Db": "C#", "D#": "Eb", "Gb": "F#", "G#": "Ab", "A#": "Bb"}
# (zoekterm, toonsoort, tempo of None)
SET = [
 ("Adele Rolling in the Deep", "C minor", 105), ("Adele Someone Like You", "A major", 67),
 ("Ed Sheeran Shape of You", "C# minor", 96), ("Michael Jackson Billie Jean", "F# minor", 117),
 ("Oasis Wonderwall", "F# minor", 87), ("Beatles Let It Be", "C major", 72),
 ("Beatles Yesterday", "F major", 97), ("Bob Marley Redemption Song", "G major", None),
 ("Eagles Hotel California", "B minor", 75), ("Ben E. King Stand by Me", "A major", 118),
 ("Bill Withers Ain't No Sunshine", "A minor", 79), ("Nirvana Smells Like Teen Spirit", "F minor", 117),
 ("Radiohead Creep", "G major", 92), ("John Lennon Imagine", "C major", 75),
 ("Beatles Hey Jude", "F major", 74), ("Eminem Lose Yourself", "D minor", 86),
 ("White Stripes Seven Nation Army", "E minor", 124), ("Mark Ronson Uptown Funk", "D minor", 115),
 ("Rick Astley Never Gonna Give You Up", "Ab major", 113), ("Luis Fonsi Despacito", "B minor", 89),
 ("a-ha Take On Me", "A major", 169), ("Stevie Wonder Superstition", "Eb minor", 100),
 ("Jeff Buckley Hallelujah", "C major", None), ("The Killers Mr. Brightside", "C# major", 148),
 ("Lorde Royals", "D major", 85), ("The Weeknd Blinding Lights", "F minor", 171),
 ("Billie Eilish bad guy", "G minor", 135), ("Dave Brubeck Take Five", "Eb minor", 172),
 ("Miles Davis So What", "D minor", 136),
 ("Glenn Gould Prelude in C major BWV 846", "C major", None),
 ("Beethoven Moonlight Sonata 1st movement Adagio sostenuto", "C# minor", None),
 ("Beethoven Für Elise", "A minor", None),
 ("Mozart Eine kleine Nachtmusik Allegro", "G major", None),
 ("Chopin Nocturne Op. 9 No. 2", "Eb major", None),
 ("Satie Gymnopédie No. 1", "D major", None), ("Debussy Clair de lune Suite bergamasque", "C# major", None),
 ("Vivaldi Spring La primavera Allegro", "E major", None),
 ("Pachelbel Canon in D", "D major", None),
]

def norm(k):
    t, m = k.split()
    return ALIAS.get(t, t), m

def mirex(est, ref):
    (et, em), (rt, rm) = norm(est), norm(ref)
    ei, ri = NOTES.index(et), NOTES.index(rt)
    if ei == ri and em == rm: return 1.0
    if em == rm and (ei - ri) % 12 in (5, 7): return 0.5
    if em != rm and rm == "major" and (ei - ri) % 12 == 9: return 0.3
    if em != rm and rm == "minor" and (ei - ri) % 12 == 3: return 0.3
    if ei == ri: return 0.2
    return 0.0

KS_MAJ = np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88])
KS_MIN = np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
def ks_key(chroma):
    scores = []
    for i in range(12):
        scores.append((np.corrcoef(chroma, np.roll(KS_MAJ, i))[0,1], f"{NOTES[i]} major"))
        scores.append((np.corrcoef(chroma, np.roll(KS_MIN, i))[0,1], f"{NOTES[i]} minor"))
    scores.sort(reverse=True)
    return scores[0][1], scores[0][0] - scores[1][0]

def tempo_ok(est, ref, octave=False):
    if ref is None or not est: return None
    if abs(est - ref) / ref <= 0.04: return True
    if octave:
        return any(abs(est * f - ref) / ref <= 0.04 for f in (0.5, 2, 1.5, 2/3))
    return False

def get(url):
    time.sleep(0.15)
    with urllib.request.urlopen(url, timeout=20) as r: return r.read()

res = []
tmp = tempfile.mkdtemp(prefix="kn-prev-")
for q, key, bpm in SET:
    s = json.loads(get("https://api.deezer.com/search?" + urllib.parse.urlencode({"q": q, "limit": 1})))
    if not s.get("data"): print("niet gevonden", q); continue
    t = json.loads(get(f"https://api.deezer.com/track/{s['data'][0]['id']}"))
    path = os.path.join(tmp, "p.mp3")
    open(path, "wb").write(get(t["preview"]))
    t0 = time.time()
    audio = es.MonoLoader(filename=path, sampleRate=44100)()
    r = {"q": q, "found": f'{t["artist"]["name"]} – {t["title"]}', "ref": key, "ref_bpm": bpm,
         "deezer_bpm": t.get("bpm") or None}
    for prof in ("temperley", "edma", "bgate", "krumhansl"):
        k, sc, strength = es.KeyExtractor(profileType=prof)(audio)
        r[f"ess_{prof}"] = f"{k} {sc}"; r[f"ess_{prof}_s"] = float(strength)
    y, sr = librosa.load(path, sr=22050, mono=True)
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr).mean(axis=1)
    r["librosa_ks"], r["librosa_margin"] = ks_key(chroma)
    bpm_e, _, conf, _, _ = es.RhythmExtractor2013(method="multifeature")(audio)
    r["ess_bpm"], r["ess_bpm_conf"] = float(bpm_e), float(conf)
    r["lib_bpm"] = float(np.atleast_1d(librosa.beat.beat_track(y=y, sr=sr)[0])[0])
    r["secs"] = round(time.time() - t0, 1)
    os.remove(path)  # geen audio bewaren
    res.append(r)
    print(f'{r["ref"]:9} | tem {r["ess_temperley"]:9} edma {r["ess_edma"]:9} ks {r["librosa_ks"]:9} | '
          f'bpm ref {bpm} ess {bpm_e:.0f} dz {r["deezer_bpm"]} | {r["found"][:45]}', flush=True)
os.rmdir(tmp)
json.dump(res, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)

print("\n== Toonsoort (n=%d): exact / MIREX-gewogen" % len(res))
for f in ("ess_temperley", "ess_edma", "ess_bgate", "ess_krumhansl", "librosa_ks"):
    sc = [mirex(r[f], r["ref"]) for r in res]
    print(f"{f:15} exact {sum(s == 1 for s in sc)}/{len(sc)}  mirex {np.mean(sc):.2f}  "
          f"vijfde/relatief/parallel {sum(s in (0.5,0.3,0.2) for s in sc)}")
# betrouwbaarheid: splits op strength (edma) en op overeenstemming tussen methoden
agree = [r for r in res if len({norm(r[f]) for f in ("ess_temperley","ess_edma","librosa_ks")}) == 1]
print(f"drie methoden eens: {len(agree)}/{len(res)}, daarvan exact goed "
      f"{sum(mirex(r['ess_edma'], r['ref']) == 1 for r in agree)}")
for thr in (0.6, 0.7, 0.8):
    hi = [r for r in res if r["ess_edma_s"] >= thr]
    print(f"edma-strength >= {thr}: {len(hi)} nummers, exact {sum(mirex(r['ess_edma'], r['ref']) == 1 for r in hi)}")
print("\n== Tempo (nummers met referentie)")
tr = [r for r in res if r["ref_bpm"]]
for f in ("ess_bpm", "lib_bpm", "deezer_bpm"):
    have = [r for r in tr if r[f]]
    print(f"{f:10} beschikbaar {len(have)}/{len(tr)}  exact±4% {sum(bool(tempo_ok(r[f], r['ref_bpm'])) for r in have)}  "
          f"incl. octaaf {sum(bool(tempo_ok(r[f], r['ref_bpm'], True)) for r in have)}")
print("gem. analysetijd per preview:", round(np.mean([r["secs"] for r in res]), 1), "s")
