import io
import json
import time

import openpyxl
import pytest
from fastapi.testclient import TestClient

from app import aanbevelingen, bibliotheek, bronnen, db, werker
from app.auth import hash_password
from app.config import get_settings

ROOT_CONTENT = __import__("pathlib").Path(__file__).resolve().parents[2] / "content"

# Nepwereld: drie artiesten in de bibliotheek, verwanten, en nummers.
ARTIESTEN = {1: "Moodymann", 2: "Theo Parrish", 3: "Mina", 10: "Kerri Chandler", 11: "Larry Heard", 12: "Patty Pravo",
             13: "Ornella Vanoni"}
TRACKS = {
    101: (1, "Shades of Jae", "USAAA0000101"), 102: (2, "Summertime Is Here", "USAAA0000102"),
    103: (3, "Se telefonando", "ITAAA0000103"), 201: (10, "Rain", None), 202: (10, "Bar A Thym", None),
    203: (11, "Can You Feel It", None), 204: (12, "La bambola", None), 205: (13, "Senza fine", None),
}
VERWANT = {1: [10, 11, 2], 2: [11, 10], 3: [12]}


def dz(tid):
    aid, titel, isrc = TRACKS[tid]
    return {"id": tid, "title": titel, "isrc": isrc, "artist": {"id": aid, "name": ARTIESTEN[aid]},
            "album": {"id": tid * 10, "title": "Album"}, "duration": 300, "bpm": 120, "gain": -9,
            "release_date": "2001-01-01", "preview": "https://cdn/p.mp3?exp=1", "type": "track"}


def lfm(artiest, titel, t=None, album="x"):
    n = {"name": titel, "artist": {"#text": artiest, "mbid": ""}, "album": {"#text": album}}
    return n | ({"date": {"uts": str(t)}} if t else {"@attr": {"nowplaying": "true"}})


MAART_1 = 1709334600  # 2024-03-01 23:10 UTC: ook in de Deezer-export van _xlsx()
SCROBBLES = [[lfm("Kerri Chandler", "Rain"), lfm("Moodymann", "Shades of Jae", MAART_1 + 86400 + 1320 + 90),
              lfm("Theo Parrish", "Summertime Is Here", MAART_1 + 3 * 86400)],
             [lfm("Moodymann", "Shades of Jae", MAART_1 + 60)]]
LFM_VERWANT = {"Mina": [("Ornella Vanoni", "0.8"), ("Patty Pravo", "0.5")], "Moodymann": [("Larry Heard", "1")]}


def nep_lastfm(p):
    m = p["method"]
    if m == "user.getinfo":
        return {"user": {"name": "Pieter_R", "playcount": "3"}} if p["user"].lower() == "pieter_r" else {
            "error": 6, "message": "User not found"}
    if m == "user.getlovedtracks":
        return {"lovedtracks": {"track": lfm("Mina", "Se telefonando", 1680000000),
                                "@attr": {"totalPages": "1"}}}
    if m == "user.getrecenttracks":
        vanaf = int(p.get("from") or 0)
        paginas = [[t for t in pag if int((t.get("date") or {}).get("uts", 0)) >= vanaf] for pag in SCROBBLES]
        paginas = [pag for pag in paginas if any("date" in t for t in pag)] or [[]]
        return {"recenttracks": {"track": paginas[p["page"] - 1], "@attr": {"totalPages": str(len(paginas))}}}
    if m == "artist.getsimilar":
        return {"similarartists": {"artist": [{"name": n, "match": x} for n, x in LFM_VERWANT.get(p["artist"], [])]}}
    return {"error": 3, "message": "Invalid method"}


def nep_get(url, params=None):
    if url == bronnen.LASTFM:
        return nep_lastfm(params)
    if url.endswith("/search/artist"):
        return {"data": [{"id": a, "name": n} for a, n in ARTIESTEN.items() if n.lower() == params["q"].lower()]}
    if "lrclib" in url:
        return None
    if url.endswith("/user/42"):
        return {"id": 42, "name": "Pieter"}
    if url.endswith("/user/42/tracks"):
        return {"data": [dz(101) | {"time_add": 1700000000}], "next": None}
    if url.endswith("/user/42/playlists"):
        return {"data": [{"id": 9, "title": "Kreuzberg", "creator": {"id": 42}},
                         {"id": 8, "title": "Van een ander", "creator": {"id": 7}}]}
    if url.endswith("/playlist/9/tracks"):
        return {"data": [dz(102), dz(101)]}
    if "/track/isrc:" in url:
        isrc = url.rsplit(":", 1)[1]
        return next((dz(t) for t, v in TRACKS.items() if v[2] == isrc), None)
    if "/track/" in url:
        return dz(int(url.rsplit("/", 1)[1]))
    if "/album/" in url:
        return {"genres": {"data": [{"name": "Dance"}]}, "release_date": "2001-01-01"}
    if url.endswith("/related"):
        aid = int(url.split("/")[-2])
        return {"data": [{"id": a, "name": ARTIESTEN[a]} for a in VERWANT.get(aid, [])]}
    if url.endswith("/top"):
        aid = int(url.split("/")[-2])
        return {"data": [dz(t) for t, v in TRACKS.items() if v[0] == aid]}
    if url.endswith("/search"):
        q = params["q"].lower()
        return {"data": [dz(t) for t, v in TRACKS.items() if v[1].lower() in q]}
    if "musicbrainz" in url and "/isrc/" in url:
        return {"recordings": [{"id": "rec"}]}
    if "musicbrainz" in url and "/recording/" in url:
        return {"genres": [{"name": "deep house", "count": 5}, {"name": "house", "count": 4}],
                "first-release-date": "1997-05-01", "artist-credit": [{"artist": {"id": "mb-a", "genres": []}}],
                "relations": []}
    if "lrclib" in url:
        return None
    return None


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("KN_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("KN_CONTENT_DIR", str(ROOT_CONTENT))
    monkeypatch.setenv("KN_STATIC_DIR", str(tmp_path / "geen-build"))
    monkeypatch.setenv("KN_PASSWORD_HASH", hash_password("geheim"))
    monkeypatch.setattr(bronnen, "_get", nep_get)
    monkeypatch.setattr(bronnen, "TEMPO", {})
    monkeypatch.setattr(werker.analyse, "beschikbaar", lambda: False)
    get_settings.cache_clear()
    from app.main import create_app

    c = TestClient(create_app())
    c.post("/api/login", json={"wachtwoord": "geheim"})
    c.data_dir = tmp_path / "data"
    yield c
    get_settings.cache_clear()


def werk_af(c, max_stappen=200):
    for _ in range(max_stappen):
        with db.verbind(c.data_dir) as con:
            db.zet_instelling(con, "kandidaten_t", int(time.time()) - 120)  # niet wachten op de minuut rust
        if not werker.stap(c.data_dir):
            return
    raise AssertionError("werker blijft bezig")


def wacht_op_taak():
    for _ in range(100):
        if not werker.taak_status()["naam"]:
            return
        time.sleep(0.02)


def test_profiel_id():
    assert bibliotheek.profiel_id("https://www.deezer.com/nl/profile/12345/playlists") == 12345
    assert bibliotheek.profiel_id(" 678 ") == 678
    assert bibliotheek.profiel_id("hallo") is None


def test_deezer_profiel_en_aanbevelingen(client):
    r = client.post("/api/bibliotheek/deezer", json={"invoer": "deezer.com/profile/42"})
    assert r.status_code == 200
    wacht_op_taak()
    assert werker.taak_status()["fout"] is None
    lijsten = client.get("/api/bibliotheek/lijsten").json()["lijsten"]
    assert {li["naam"] for li in lijsten} == {"Favorieten", "Kreuzberg"}  # lijst van een ander niet
    assert len(client.get("/api/bibliotheek/tracks").json()["nummers"]) == 2

    werk_af(client)
    t = client.get("/api/bibliotheek/nummer/101").json()
    assert t["mb_genres"] == ["deep house", "house"] and t["jaar"] == 1997 and t["verrijkt"] == 1
    assert t["in_bibliotheek"]

    o = client.get("/api/ontdek").json()
    ids = [n["id"] for n in o["nummers"]]
    assert 201 in ids and 203 in ids and 101 not in ids  # alleen nieuwe artiesten
    kerri = next(n for n in o["nummers"] if n["id"] == 201)
    assert "Moodymann" in kerri["uitleg"] and "Dance staat op" in kerri["uitleg"]
    assert client.get("/api/ontdek?genre=dance").json()["totaal"] == len(ids)
    assert client.get("/api/ontdek?genre=opera").json()["totaal"] == 0

    # skip: weg uit de lijst, artiest weegt minder; like: in de bibliotheek
    client.post("/api/ontdek/203", json={"soort": "skip"})
    client.post("/api/ontdek/201", json={"soort": "like"})
    werk_af(client)
    ids2 = [n["id"] for n in client.get("/api/ontdek").json()["nummers"]]
    assert 203 not in ids2 and 201 not in ids2
    assert any(li["naam"] == "Knuckles: likes" for li in client.get("/api/bibliotheek/lijsten").json()["lijsten"])

    # opnieuw importeren dupliceert niets
    client.post("/api/bibliotheek/deezer", json={"invoer": "42"})
    wacht_op_taak()
    st = client.get("/api/bibliotheek/status").json()
    assert st["bibliotheek"] == 3 and st["lijsten"] == 3


def _xlsx() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "4_favouriteSongs"
    ws.append(["Song Title", "Artist", "Album Title", "ISRC", "Date Added"])
    ws.append(["Se telefonando", "Mina", "Studio Uno 66", "ITAAA0000103", "2023-04-01 10:00:00"])
    h = wb.create_sheet("10_listeningHistory")
    h.append(["Song Title", "Artist", "ISRC", "Album Title", "IP Address", "Listening Time", "Platform Name", "Date"])
    h.append(["Shades of Jae", "Moodymann", "USAAA0000101", "x", "1.2.3.4", 312, "ios", "2024-03-01 23:10:00"])
    h.append(["Shades of Jae", "Moodymann", "USAAA0000101", "x", "1.2.3.4", 280, "ios", "2024-03-02 23:30:00"])
    h.append(["Shades of Jae", "Moodymann", "USAAA0000101", "x", "1.2.3.4", 5, "ios", "2024-03-03 23:30:00"])
    h.append(["Rain", "Kerri Chandler", "", "x", "1.2.3.4", 200, "web", "2024-03-04 08:00:00"])
    wb.create_sheet("1_userInfo").append(["Email", "Country"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_export_xlsx(client):
    r = client.post("/api/bibliotheek/export",
                    files={"bestand": ("deezer.xlsx", _xlsx(), "application/octet-stream")}).json()
    soorten = {v["tabblad"]: v["soort"] for v in r["verslag"]}
    assert soorten == {"4_favouriteSongs": "favorieten", "10_listeningHistory": "geschiedenis", "1_userInfo": None}
    assert r["nieuw"] == 3  # Mina, Moodymann (2 beurten, 1 te kort), Kerri via zoeken
    werk_af(client)
    st = client.get("/api/bibliotheek/status").json()
    assert st["te_koppelen"] == 0 and st["onbekend"] == 0
    assert st["luisterbeurten"] == 3 and st["bibliotheek"] == 3
    # opnieuw dezelfde export: niets nieuws
    r2 = client.post("/api/bibliotheek/export", files={"bestand": ("deezer.xlsx", _xlsx(), "x")}).json()
    assert r2["nieuw"] == 0
    werk_af(client)
    assert client.get("/api/bibliotheek/status").json()["luisterbeurten"] == 3
    p = client.get("/api/bibliotheek/profiel").json()
    assert p["luisterbeurten"] == 3 and sum(map(sum, p["momenten"])) == 3
    assert p["genres"][0][0] == "deep house"


def test_export_csv_frans(client):
    csv = "Titre;Artiste;ISRC;Date\nSe telefonando;Mina;ITAAA0000103;01/04/2023 10:00\nOnbekend;Niemand;;\n"
    r = client.post("/api/bibliotheek/export",
                    files={"bestand": ("favoris.csv", csv.encode(), "text/csv")}).json()
    assert r["verslag"][0]["soort"] == "favorieten" and r["nieuw"] == 2
    werk_af(client)
    st = client.get("/api/bibliotheek/status").json()
    assert st["bibliotheek"] == 1 and st["onbekend"] == 1


def test_export_onzin(client):
    r = client.post("/api/bibliotheek/export", files={"bestand": ("x.pdf", b"%PDF", "application/pdf")})
    assert r.status_code == 422


def test_eigen_taal_blijft(client):
    client.post("/api/bibliotheek/deezer", json={"invoer": "42"})
    wacht_op_taak()
    client.post("/api/bibliotheek/nummer/101/taal", json={"taal": "en"})
    werk_af(client)
    assert client.get("/api/bibliotheek/nummer/101").json()["taal"] == "en"


def test_analyse_uit(client):
    r = client.post("/api/bibliotheek/nummer/101/analyse")
    assert r.status_code == 503


def test_analyse_met_nep_subproces(client, monkeypatch):
    client.post("/api/bibliotheek/deezer", json={"invoer": "42"})
    wacht_op_taak()
    ruw = {"toonsoorten": [["A", "minor", 0.9]] * 3, "bpm": 124.0, "bpm_zeker": 3.5,
           "akkoorden_per_tel": ["Am"] * 4 + ["F"] * 4 + ["C"] * 4 + ["G"] * 4 + ["Am"] * 4 + ["F"] * 4 + ["C"] * 4
           + ["G"] * 4 + ["Am"] * 4 + ["F"] * 4 + ["C"] * 4 + ["G"] * 4,
           "luidheid_db": -9, "aanslagen": 4, "helderheid": 2000}

    class P:
        stdout = json.dumps(ruw)
        stderr = ""

    monkeypatch.setattr(werker.analyse, "beschikbaar", lambda: True)
    monkeypatch.setattr(werker.subprocess, "run", lambda *a, **k: P())
    werk_af(client)
    t = client.get("/api/bibliotheek/nummer/101").json()
    assert t["a_status"] == "klaar" and t["toon"] == "A" and t["modus"] == "mineur"
    assert t["progressie"] == "i–VI–III–VII" and t["progressie_les"] == "progressies"
    assert t["camelot"] == "8A" and abs(t["tempo"] - 122) < 3
    assert client.get("/api/bibliotheek/profiel").json()["toonsoorten"][0][0] == "A mineur"
    assert client.get("/api/ontdek?camelot=8A").status_code == 200


def test_camelot():
    assert aanbevelingen.camelot("A", "mineur") == "8A"
    assert aanbevelingen.camelot("C", "majeur") == "8B"
    assert aanbevelingen.camelot("Db", "majeur") == "3B"


def test_kaarten_zonder_token(client):
    r = client.post("/api/kaarten/wunderkammer", json={"formaat": "knuckles-kaarten/1", "items": []})
    assert r.status_code == 503
    r = client.post("/api/kaarten/wunderkammer", json={"formaat": "iets", "items": []})
    assert r.status_code == 422


def test_lastfm_naam_en_namen():
    assert bibliotheek.lastfm_naam("https://www.last.fm/nl/user/Pieter_R/library") == "Pieter_R"
    assert bibliotheek.lastfm_naam(" pieter_r ") == "pieter_r"
    assert bibliotheek.lastfm_naam("niet geldig!") is None
    assert bronnen.zelfde_naam("Beyoncé", "BEYONCE") and not bronnen.zelfde_naam("坂本龍一", "細野晴臣")
    assert bronnen.zelfde_naam("坂本龍一", "坂本龍一")


def test_lastfm_zonder_sleutel(client):
    r = client.post("/api/bibliotheek/lastfm", json={"invoer": "pieter_r"})
    assert r.status_code == 503
    assert client.get("/api/bibliotheek/status").json()["lastfm_kan"] is False


def test_lastfm_import_en_aanbevelingen(client, monkeypatch):
    monkeypatch.setenv("KN_LASTFM_KEY", "sleutel")
    get_settings.cache_clear()
    assert client.post("/api/bibliotheek/lastfm", json={"invoer": "niemand"}).status_code == 200
    wacht_op_taak()
    assert "bestaat niet" in werker.taak_status()["fout"]

    client.post("/api/bibliotheek/export", files={"bestand": ("deezer.xlsx", _xlsx(), "x")})
    r = client.post("/api/bibliotheek/lastfm", json={"invoer": "last.fm/user/pieter_r"})
    assert r.status_code == 200
    wacht_op_taak()
    st = werker.taak_status()
    assert st["fout"] is None and st["laatste"] == "lastfm"
    # 'nu bezig' telt niet; Moodymann is wel een nieuwe regel (Last.fm op naam, de export op ISRC)
    assert st["uitkomst"] == {"naam": "Pieter_R", "loved": 1, "scrobbles": 3, "nieuw": 3}
    werk_af(client)
    s = client.get("/api/bibliotheek/status").json()
    assert s["onbekend"] == 0 and s["lastfm"]["naam"] == "Pieter_R"
    # export: 3 beurten; Last.fm: twee keer dezelfde beurt binnen 5 minuten, één nieuwe (Theo Parrish)
    assert s["luisterbeurten"] == 4
    assert any(li["naam"] == "Loved (Last.fm)" for li in client.get("/api/bibliotheek/lijsten").json()["lijsten"])

    nummers = {n["id"]: n for n in client.get("/api/ontdek").json()["nummers"]}
    assert "Last.fm-luisteraars van Mina" in nummers[205]["uitleg"]  # alleen Last.fm kent Ornella Vanoni
    assert "allebei" in nummers[203]["uitleg"]  # Larry Heard: Deezer én Last.fm
    assert 201 not in nummers  # Kerri Chandler staat al in de bibliotheek

    # tweede keer: alleen nieuwer dan de laatste scrobble
    client.post("/api/bibliotheek/lastfm", json={"invoer": "Pieter_R"})
    wacht_op_taak()
    assert werker.taak_status()["uitkomst"]["scrobbles"] == 0
    werk_af(client)
    assert client.get("/api/bibliotheek/status").json()["luisterbeurten"] == 4


def test_lastfm_valt_uit_aanbevelingen_gaan_door(client, monkeypatch):
    monkeypatch.setenv("KN_LASTFM_KEY", "sleutel")
    get_settings.cache_clear()

    def kapot(url, params=None):
        if url == bronnen.LASTFM:
            raise bronnen.BronFout("Last.fm: HTTP 500")
        return nep_get(url, params)

    monkeypatch.setattr(bronnen, "_get", kapot)
    client.post("/api/bibliotheek/deezer", json={"invoer": "42"})
    wacht_op_taak()
    werk_af(client)
    ids = [n["id"] for n in client.get("/api/ontdek").json()["nummers"]]
    assert 201 in ids and 205 not in ids
