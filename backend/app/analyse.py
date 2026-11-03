"""Audio-analyse van één preview, als los proces: `python -m app.analyse <preview-url>` → JSON op stdout.

Draait apart zodat essentia (±170 MB) alleen geheugen gebruikt zolang een analyse duurt. De mp3 komt in een
tijdelijk bestand en wordt direct daarna verwijderd: er wordt geen audio bewaard.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile

import httpx

SR = 44100


def beschikbaar() -> bool:
    import importlib.util

    return importlib.util.find_spec("essentia") is not None


def analyseer(pad: str) -> dict:
    import essentia

    essentia.log.infoActive = False
    essentia.log.warningActive = False
    import essentia.standard as es
    import numpy as np

    audio = es.MonoLoader(filename=pad, sampleRate=SR)()
    if len(audio) < SR * 5:
        raise ValueError("fragment te kort")

    toonsoorten = []
    for profiel in ("edma", "bgate", "krumhansl"):
        k, schaal, sterkte = es.KeyExtractor(profileType=profiel)(audio)
        toonsoorten.append([k, schaal, round(float(sterkte), 3)])

    bpm, tikken, zeker, _, _ = es.RhythmExtractor2013(method="multifeature")(audio)

    # akkoorden: HPCP per frame → ChordsDetection → per tel het meest voorkomende label
    hop = 2048
    venster, spectrum = es.Windowing(type="blackmanharris62"), es.Spectrum()
    pieken = es.SpectralPeaks(orderBy="magnitude", magnitudeThreshold=1e-5, minFrequency=40, maxFrequency=5000,
                              maxPeaks=60)
    hpcp = es.HPCP(size=12)
    centroid = es.Centroid(range=SR / 2)
    frames, helder = [], []
    for fr in es.FrameGenerator(audio, frameSize=8192, hopSize=hop):
        spec = spectrum(venster(fr))
        f, m = pieken(spec)
        frames.append(hpcp(f, m))
        helder.append(centroid(spec))
    labels, _ = es.ChordsDetection(hopSize=hop, windowSize=2)(np.array(frames))
    per_tel = []
    tijden = list(tikken)
    for a, b in zip(tijden, tijden[1:], strict=False):
        i0, i1 = int(a * SR / hop), max(int(a * SR / hop) + 1, int(b * SR / hop))
        stuk = labels[i0:i1]
        per_tel.append(max(set(stuk), key=stuk.count) if stuk else "N")

    luidheid = float(10 * np.log10(np.mean(audio.astype(np.float64) ** 2) + 1e-12))
    aanslagen = len(tikken) and es.OnsetRate()(audio)[1]
    return {
        "toonsoorten": toonsoorten,
        "bpm": round(float(bpm), 2),
        "bpm_zeker": round(float(zeker), 2),
        "akkoorden_per_tel": per_tel,
        "luidheid_db": round(luidheid, 2),
        "aanslagen": round(float(aanslagen), 2),
        "helderheid": round(float(np.mean(helder)) if helder else 0.0, 1),  # Hz
    }


def main(url: str) -> int:
    fd, pad = tempfile.mkstemp(prefix="kn-preview-", suffix=".mp3")
    try:
        with os.fdopen(fd, "wb") as f, httpx.stream("GET", url, timeout=30, follow_redirects=True) as r:
            r.raise_for_status()
            for stuk in r.iter_bytes():
                f.write(stuk)
        print(json.dumps(analyseer(pad)))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"fout": f"{type(exc).__name__}: {exc}"[:300]}))
        return 1
    finally:
        os.remove(pad)  # geen audio bewaren


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
