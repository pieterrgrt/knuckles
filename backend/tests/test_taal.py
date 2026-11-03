import pytest
from fastapi.testclient import TestClient

from app import bronnen, taal
from app.auth import hash_password
from app.config import get_settings

ROOT_CONTENT = __import__("pathlib").Path(__file__).resolve().parents[2] / "content"

# Zelf geschreven zinnen, geen songteksten.
VOORBEELDEN = {
    "it": "Questa sera non torno a casa, perché il mare è ancora caldo e tu sei qui con me come sempre.",
    "fr": "Ce soir je ne rentre pas, parce que la mer est encore chaude et tu es là avec moi comme toujours.",
    "de": "Heute Abend gehe ich nicht nach Hause, weil das Meer noch warm ist und du bist hier mit mir wie immer.",
    "es": "Esta noche no vuelvo a casa, porque el mar todavía está caliente y tú estás aquí conmigo como siempre.",
    "pt": "Esta noite eu não volto para casa, porque o mar ainda está quente e você está aqui comigo como sempre.",
    "en": "Tonight I am not going home, because the sea is still warm and you are here with me like always.",
    "nl": "Vanavond ga ik niet naar huis, want de zee is nog warm en jij bent hier met mij zoals altijd.",
}


@pytest.mark.parametrize("code,zin", VOORBEELDEN.items())
def test_detectie(code, zin):
    assert taal.detecteer(zin)["taal"] == code


def test_detectie_te_kort():
    assert taal.detecteer("ciao bella")["taal"] is None


def test_regels():
    assert taal.regels("a\n\n  b \n") == ["a", "b"]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("KN_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("KN_CONTENT_DIR", str(ROOT_CONTENT))
    monkeypatch.setenv("KN_STATIC_DIR", str(tmp_path / "geen-build"))
    monkeypatch.setenv("KN_PASSWORD_HASH", hash_password("geheim"))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    get_settings.cache_clear()
    from app.main import create_app

    c = TestClient(create_app())
    c.post("/api/login", json={"wachtwoord": "geheim"})
    yield c
    get_settings.cache_clear()


def nep_get(url, params=None):
    if url.endswith("/search"):
        return {"data": [{"id": 7, "title": "Canzone", "artist": {"name": "Artista"}, "album": {"title": "Disco"},
                          "duration": 200, "type": "track"}]}
    if "/track/7" in url:
        return {"id": 7, "title": "Canzone", "artist": {"name": "Artista"}, "album": {"title": "Disco"},
                "duration": 200, "preview": "https://cdn/p.mp3?exp=1", "bpm": 120, "isrc": "X", "link": "https://dz/7"}
    if url.endswith("/get"):
        return {"plainLyrics": VOORBEELDEN["it"] + "\n" + VOORBEELDEN["it"], "instrumental": False}
    return None


def test_nummer_en_cache(client, monkeypatch):
    aanroepen = []
    monkeypatch.setattr(bronnen, "_get", lambda u, p=None: aanroepen.append(u) or nep_get(u, p))
    r = client.get("/api/deezer/zoek?q=canzone").json()
    assert r["resultaten"][0]["titel"] == "Canzone"
    n = client.get("/api/taal/nummer/7").json()
    assert n["detectie"]["taal"] == "it" and len(n["regels"]) == 2 and n["vertaling"] is None
    assert n["vertalen_kan"] is False
    voor = len(aanroepen)
    client.get("/api/taal/nummer/7")
    assert len(aanroepen) == voor  # metadata en tekst uit de cache
    # preview-link nooit in de cache: track haalt altijd vers op
    assert client.get("/api/deezer/track/7").json()["preview"].startswith("https://")
    assert len(aanroepen) == voor + 1


def test_vertalen_zonder_sleutel(client, monkeypatch):
    monkeypatch.setattr(bronnen, "_get", lambda u, p=None: nep_get(u, p))
    r = client.post("/api/taal/nummer/7/vertaal")
    assert r.status_code == 503 and "ANTHROPIC_API_KEY" in r.json()["detail"]


def test_kalk_zonder_token(client):
    r = client.post("/api/taal/kalk", json={"woord": "cuore", "lemma": "il cuore", "taal": "it"})
    assert r.status_code == 503


def test_dj_pad_in_inhoud(client):
    b = client.get("/api/content").json()
    assert "theorie" in b["paden"]
    assert len(b["stijlen"]["knopen"]) > 30 and b["stijlen"]["quiz"]["niveaus"]


def test_lrclib_get_faalt_dan_zoeken(client, monkeypatch):
    def nep(u, p=None):
        if u.endswith("/get"):
            raise bronnen.BronFout("HTTP 503")
        if u.endswith("/api/search"):
            return [{"plainLyrics": VOORBEELDEN["fr"] * 2, "duration": 199}, {"plainLyrics": "x", "duration": 50}]
        return nep_get(u, p)

    monkeypatch.setattr(bronnen, "_get", nep)
    n = client.get("/api/taal/nummer/7").json()
    assert n["detectie"]["taal"] == "fr" and n["tekst_fout"] is None


def test_lrclib_helemaal_weg(client, monkeypatch):
    def nep(u, p=None):
        if "lrclib" in u:
            raise bronnen.BronFout("HTTP 503")
        return nep_get(u, p)

    monkeypatch.setattr(bronnen, "_get", nep)
    n = client.get("/api/taal/nummer/7").json()
    assert n["regels"] == [] and "LRCLIB" in n["tekst_fout"]
