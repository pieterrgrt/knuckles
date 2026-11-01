"""Haalbaarheid: akkoordschatting (essentia ChordsDetection op HPCP) op synthese en previews."""
import json, os, resource, tempfile, time, urllib.parse, urllib.request
import numpy as np
import essentia.standard as es

SR = 44100
NOTES = ["C","C#","D","Eb","E","F","F#","G","Ab","A","Bb","B"]
def midi_hz(m): return 440 * 2 ** ((m - 69) / 12)
def tone(f, dur):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-2.5 * t)
    return sum((0.6 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) for k in range(5)) * env
def chord(root, quality, dur):
    iv = {"": [0, 4, 7], "m": [0, 3, 7], "7": [0, 4, 7, 10]}[quality]
    sig = sum(tone(midi_hz(60 + root + i), dur) for i in iv) + 1.2 * tone(midi_hz(36 + root), dur)
    return sig
def synth(prog, beats=4, bpm=100):
    return np.concatenate([chord(NOTES.index(r.rstrip("m7")), r[len(r.rstrip("m7")):], beats * 60 / bpm)
                           for r in prog * 2]).astype(np.float32) / 4

def chords(audio):
    w, s, sp, pk, hp = es.Windowing(type="blackmanharris62"), es.Spectrum(), es.SpectralPeaks(
        orderBy="magnitude", magnitudeThreshold=1e-5, minFrequency=40, maxFrequency=5000, maxPeaks=60), None, es.HPCP(size=12)
    frames = []
    for fr in es.FrameGenerator(audio, frameSize=8192, hopSize=2048):
        f, m = sp(s(w(fr))); frames.append(hp(f, m))
    ch, strength = es.ChordsDetection(hopSize=2048, windowSize=2)(np.array(frames))
    # samenvatten: opeenvolgende gelijke labels samenvoegen, korte (<4 frames) weglaten
    out, prev, n = [], None, 0
    for c in ch + ["_"]:
        if c == prev: n += 1; continue
        if prev and n >= 4 and (not out or out[-1] != prev): out.append(prev)
        prev, n = c, 1
    return out, float(np.mean(strength))

PROGS = {"I–V–vi–IV in C": ["C", "G", "Am", "F"], "ii–V–I in Bb (zonder 7)": ["Cm", "F", "Bb", "Bb"],
         "Andalusisch in Am": ["Am", "G", "F", "E"], "i–VI–III–VII in Am": ["Am", "F", "C", "G"],
         "blues I–IV–V in A (septiem)": ["A7", "D7", "A7", "E7"]}
print("== Synthese (waarheid bekend)")
for name, p in PROGS.items():
    est, st = chords(synth(p))
    print(f"{name:28} verwacht {p}  geschat {est[:8]}  (sterkte {st:.2f})")

def get(url):
    time.sleep(0.15)
    with urllib.request.urlopen(url, timeout=20) as r: return r.read()
SONGS = [("Ben E. King Stand by Me", "A F#m D E"), ("Beatles Let It Be", "C G Am F"),
         ("Ray Charles Hit the Road Jack", "Am G F E"), ("Luis Fonsi Despacito", "Bm G D A"),
         ("John Lennon Imagine", "C Cmaj7 F"), ("Adele Rolling in the Deep", "Cm Bb Ab ..."),
         ("Michael Jackson Billie Jean", "F#m G#m/F# ... (vamp)")]
print("\n== Previews (bekende progressie, kwalitatief)")
tmp = tempfile.mkdtemp()
for q, ref in SONGS:
    t = json.loads(get("https://api.deezer.com/search?" + urllib.parse.urlencode({"q": q, "limit": 1})))["data"][0]
    p = os.path.join(tmp, "p.mp3"); open(p, "wb").write(get(t["preview"]))
    est, st = chords(es.MonoLoader(filename=p, sampleRate=SR)()); os.remove(p)
    print(f"{q:32} bekend: {ref:22} geschat: {' '.join(est[:12])}  ({st:.2f})")
os.rmdir(tmp)
print("piek-RSS MB:", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
