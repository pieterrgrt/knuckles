import json

import pytest
from fastapi.testclient import TestClient

from app import sso
from app.auth import hash_password, verify_password
from app.config import get_settings

ROOT_CONTENT = __import__("pathlib").Path(__file__).resolve().parents[2] / "content"
SSO_GEHEIM = "x" * 40


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("KN_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("KN_CONTENT_DIR", str(ROOT_CONTENT))
    monkeypatch.setenv("KN_STATIC_DIR", str(tmp_path / "geen-build"))
    monkeypatch.setenv("KN_PASSWORD_HASH", hash_password("geheim"))
    monkeypatch.setenv("KN_SSO_SECRET", SSO_GEHEIM)
    get_settings.cache_clear()
    from app.main import create_app

    yield TestClient(create_app())
    get_settings.cache_clear()


def test_wachtwoord_hash():
    h = hash_password("abc")
    assert verify_password("abc", h) and not verify_password("abd", h)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["ok"]


def test_inloggen_vereist(client):
    assert client.get("/api/content").status_code == 401
    assert client.get("/api/sync").status_code == 401
    assert client.post("/api/login", json={"wachtwoord": "fout"}).status_code == 401
    r = client.post("/api/login", json={"wachtwoord": "geheim"})
    assert r.status_code == 200 and sso.COOKIE in r.cookies
    assert client.get("/api/me").json()["ingelogd"]


def test_sso_cookie_logt_in(client):
    client.cookies.set(sso.COOKIE, sso.maak("pieter", SSO_GEHEIM))
    assert client.get("/api/content").status_code == 200


def test_sync_nieuwste_wint(client):
    client.post("/api/login", json={"wachtwoord": "geheim"})
    client.post("/api/sync", json={"items": {"a": {"v": 1, "t": 100}}})
    r = client.post("/api/sync", json={"items": {"a": {"v": 0, "t": 50}, "b": {"v": [1], "t": 5}}})
    assert r.json()["items"] == {"a": {"v": 1, "t": 100}, "b": {"v": [1], "t": 5}}
    r = client.post("/api/sync", json={"items": {"a": {"v": 2, "t": 200}}})
    assert r.json()["items"]["a"] == {"v": 2, "t": 200}


def test_inhoud_compleet(client):
    client.post("/api/login", json={"wachtwoord": "geheim"})
    b = client.get("/api/content").json()
    genoemd = [s for h in b["leerpad"]["hoofdstukken"] for s in h["lessen"]]
    assert genoemd and set(genoemd) <= set(b["lessen"])
    for les in b["lessen"].values():
        assert les["titel"] and les["body"].strip()
        # interactieve blokken moeten geldige JSON zijn
        for blok in les["body"].split("```")[1::2]:
            taal, _, inhoud = blok.partition("\n")
            if taal.strip() in ("klavier", "gitaar", "notenbalk", "speel", "vraag", "ritme"):
                json.loads(inhoud)
    assert {"intervallen", "akkoorden", "cadensen", "progressies", "toonladders", "noten"} <= set(b["oefeningen"])


def test_spa_fallback_en_api_404(client):
    assert client.get("/api/bestaat-niet").status_code == 404
    assert client.get("/leren/intervallen").status_code == 200


def test_head_op_spa(client):
    assert client.head("/").status_code == 200
