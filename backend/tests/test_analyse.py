from app import analyse_kern as k


def test_toonsoort_eens():
    r = k.toonsoort([("A", "minor"), ("A", "minor"), ("A", "minor")])
    assert (r["toon"], r["modus"], r["zeker"], r["alt"]) == ("A", "mineur", 0.9, None)


def test_toonsoort_relatief_twee_tegen_een():
    r = k.toonsoort([("B", "minor"), ("D", "major"), ("D", "major")])
    assert r["toon"] == "D" and r["modus"] == "majeur" and r["alt"] == "B mineur" and r["zeker"] == 0.65


def test_toonsoort_oneens():
    r = k.toonsoort([("C", "major"), ("F#", "minor"), ("Bb", "major")])
    assert r["zeker"] < 0.5


def test_toonnamen():
    assert k.toonsoort([("G#", "major")] * 3)["toon"] == "Ab"
    assert k.toonsoort([("Ab", "minor")] * 3)["toon"] == "G#"


def test_tempo():
    assert k.tempo(120.2, 3, 119.8)["zeker"] == 0.9
    t = k.tempo(148, 2, 74)  # ballad verdubbeld
    assert t["tempo"] == 74 and t["alt"] == 148 and t["zeker"] == 0.5
    assert k.tempo(None, None, None)["tempo"] is None
    assert k.tempo(60, 1, None)["alt"] == 120


def test_progressie_pop_en_ruis():
    tel = []
    for _ in range(3):
        tel += ["A"] * 8 + ["E"] + ["F#m"] * 8 + ["D"] * 8  # één tel ruis
    # I–V–vi–IV ontbreekt V: lus van 3 (I–vi–IV) komt 3× voor
    r = k.progressie(tel, "A", "majeur", 0.9)
    assert r["progressie"] == "I–vi–IV"
    tel = (["Bm"] * 4 + ["G"] * 4 + ["D"] * 4 + ["A"] * 4) * 3
    r = k.progressie(tel, "D", "majeur", 0.65)
    assert r["progressie"] in ("vi–IV–I–V", "I–V–vi–IV") and r["naam"]


def test_progressie_onzekere_toon():
    tel = (["Am"] * 4 + ["F"] * 4 + ["C"] * 4 + ["G"] * 4) * 3
    r = k.progressie(tel, "A", "mineur", 0.3)
    assert r["progressie"] is None and r["akkoorden"]


def test_andalusisch():
    tel = (["Am"] * 4 + ["G"] * 4 + ["F"] * 4 + ["E"] * 4) * 3
    r = k.progressie(tel, "A", "mineur", 0.9)
    assert r["progressie"] == "i–VII–VI–V" and r["les"] == "cadensen"


def test_spelling():
    assert k.spel("C#", k.noot("Ab"), "majeur") == "Db"
    assert k.spel("Eb", k.noot("E"), "majeur") == "D#"


def test_energie():
    rustig = k.energie(-16, 70, {"aanslagen": 1, "helderheid": 900})
    druk = k.energie(-6, 128, {"aanslagen": 5, "helderheid": 3000})
    assert 1 <= rustig < druk <= 10
