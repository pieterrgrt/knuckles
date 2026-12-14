"""Knuckles: API + statische PWA."""

from __future__ import annotations

import time
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.sessions import SessionMiddleware

from . import aanbevelingen, analyse, analyse_kern, bibliotheek, bronnen, content, db, sso, taal, werker
from .auth import EIGENAAR, require_user, verify_password
from .config import get_settings

SESSIE_DAGEN = 180


class SsoMiddleware(BaseHTTPMiddleware):
    """Wie elders op regoort.me is ingelogd (geldige regoort_sso-cookie van de eigenaar), is hier ook ingelogd."""

    async def dispatch(self, request: Request, call_next):
        s = get_settings()
        ingelogd = request.session.get("user") == EIGENAAR
        if not ingelogd and sso.lees(request.cookies.get(sso.COOKIE), s.sso_secret) == EIGENAAR:
            request.session["user"] = EIGENAAR
        return await call_next(request)


class Inlog(BaseModel):
    wachtwoord: str


class Sync(BaseModel):
    items: dict = {}


class KalkWoord(BaseModel):
    woord: str
    lemma: str = ""
    betekenis: str = ""
    taal: str | None = None
    titel: str = ""
    artiest: str = ""


class DeezerProfiel(BaseModel):
    invoer: str


class Oordeel(BaseModel):
    soort: str  # like | skip | wis


class EigenTaal(BaseModel):
    taal: str | None = None


class Kaarten(BaseModel):
    formaat: str
    items: list[dict]


_pogingen: dict[str, list[float]] = {}


def _te_vaak(ip: str) -> bool:
    nu = time.time()
    lijst = [t for t in _pogingen.get(ip, []) if nu - t < 600]
    _pogingen[ip] = lijst
    return len(lijst) >= 10


def create_app() -> FastAPI:
    s = get_settings()
    @asynccontextmanager
    async def levensloop(_app):
        werker.start(s.data_dir)
        yield
        werker.stop()

    app = FastAPI(title="Knuckles", docs_url=None, redoc_url=None, openapi_url=None, lifespan=levensloop)
    app.add_middleware(SsoMiddleware)
    # Middleware die later wordt toegevoegd draait eerder: sessies moeten er zijn vóór SSO.
    app.add_middleware(
        SessionMiddleware,
        secret_key=s.session_secret,
        session_cookie="knuckles",
        max_age=SESSIE_DAGEN * 86400,
        same_site="lax",
        https_only=s.cookie_secure,
    )

    @app.get("/health")
    def health():
        try:
            with db.verbind(s.data_dir) as con:
                con.execute("SELECT 1")
            content.bundel(s.content_dir)
        except Exception as exc:  # noqa: BLE001
            return JSONResponse({"ok": False, "fout": str(exc)}, status_code=503)
        return {"ok": True}

    @app.get("/api/me")
    def me(request: Request):
        return {"ingelogd": request.session.get("user") == EIGENAAR}

    @app.post("/api/login")
    def login(body: Inlog, request: Request):
        ip = request.client.host if request.client else "?"
        if _te_vaak(ip):
            raise HTTPException(429, "Te veel pogingen; probeer het over tien minuten opnieuw.")
        if not s.password_hash or not verify_password(body.wachtwoord, s.password_hash):
            _pogingen.setdefault(ip, []).append(time.time())
            raise HTTPException(401, "Onjuist wachtwoord")
        request.session["user"] = EIGENAAR
        resp = JSONResponse({"ingelogd": True})
        sso.zet(resp, EIGENAAR, s.sso_secret, s.sso_domain, secure=s.cookie_secure)
        return resp

    @app.post("/api/logout")
    def logout(request: Request):
        request.session.clear()
        resp = JSONResponse({"ingelogd": False})
        sso.wis(resp, s.sso_domain)
        return resp

    @app.get("/api/content")
    def inhoud(_: str = Depends(require_user)):
        return content.bundel(s.content_dir)

    @app.get("/api/sync")
    def sync_get(user: str = Depends(require_user)):
        with db.verbind(s.data_dir) as con:
            return {"items": db.alles(con, user)}

    @app.post("/api/sync")
    def sync_post(body: Sync, user: str = Depends(require_user)):
        with db.verbind(s.data_dir) as con:
            return {"items": db.samenvoegen(con, user, body.items)}

    # ---------- Deezer (publiek, zonder token) ----------
    def _bron(fn, *args):
        try:
            with db.verbind(s.data_dir) as con:
                return fn(con, *args)
        except bronnen.BronFout as exc:
            raise HTTPException(502, str(exc)) from exc

    @app.get("/api/deezer/zoek")
    def deezer_zoek(q: str = "", _: str = Depends(require_user)):
        return {"resultaten": _bron(bronnen.zoek, q)}

    @app.get("/api/deezer/track/{track_id}")
    def deezer_track(track_id: int, _: str = Depends(require_user)):
        return _bron(bronnen.track, track_id)

    # ---------- Taal ----------
    @app.get("/api/taal/nummer/{track_id}")
    def taal_nummer(track_id: int, _: str = Depends(require_user)):
        """Metadata, songtekst (uit de cache of LRCLIB), gedetecteerde taal, en de vertaling als die al bestaat."""
        try:
            with db.verbind(s.data_dir) as con:
                meta = bronnen.track_meta(con, track_id)
                lt = bronnen.songtekst(con, meta)
                tekst = lt["tekst"]
                det = taal.detecteer(tekst) if tekst else {"taal": None, "zekerheid": 0.0, "scores": {}}
                vertaling = db.cache_lees(con, taal.vertaling_sleutel(s.claude_model, tekst)) if tekst else None
        except bronnen.BronFout as exc:
            raise HTTPException(502, str(exc)) from exc
        return {
            "meta": meta,
            "regels": taal.regels(tekst) if tekst else [],
            "instrumentaal": lt["instrumentaal"],
            "tekst_fout": lt.get("fout"),
            "detectie": det,
            "vertaling": vertaling,
            "vertalen_kan": bool(s.anthropic_api_key),
            "kalk_kan": len(s.kalk_token) >= 24,
        }

    @app.post("/api/taal/nummer/{track_id}/vertaal")
    def taal_vertaal(track_id: int, _: str = Depends(require_user)):
        try:
            with db.verbind(s.data_dir) as con:
                meta = bronnen.track_meta(con, track_id)
                tekst = bronnen.songtekst(con, meta)["tekst"]
                if not tekst:
                    raise HTTPException(404, "Geen songtekst gevonden")
                return taal.vertaal(con, s, meta, tekst, taal.detecteer(tekst)["taal"])
        except bronnen.BronFout as exc:
            raise HTTPException(502, str(exc)) from exc
        except taal.VertaalFout as exc:
            raise HTTPException(503, str(exc)) from exc

    @app.post("/api/taal/kalk")
    def taal_kalk(body: KalkWoord, _: str = Depends(require_user)):
        try:
            r = taal.naar_kalk(s, body.model_dump())
        except taal.VertaalFout as exc:
            raise HTTPException(503, str(exc)) from exc
        return {"ok": True, "samenvatting": r.get("samenvatting", "")}

    @app.get("/api/taal/status")
    def taal_status(_: str = Depends(require_user)):
        with db.verbind(s.data_dir) as con:
            uitgaven = taal.maand_uitgaven(con)
        return {"model": s.claude_model, "uitgaven_30d": round(uitgaven, 4), "budget": s.llm_budget_usd,
                "vertalen_kan": bool(s.anthropic_api_key), "kalk_kan": len(s.kalk_token) >= 24}

    # ---------- Bibliotheek (fase 1) ----------
    @app.get("/api/bibliotheek/status")
    def bib_status(_: str = Depends(require_user)):
        with db.verbind(s.data_dir) as con:
            st = bibliotheek.status(con)
        return st | {"taak": werker.taak_status(), "analyse_kan": analyse.beschikbaar()}

    @app.post("/api/bibliotheek/deezer")
    def bib_deezer(body: DeezerProfiel, _: str = Depends(require_user)):
        uid = bibliotheek.profiel_id(body.invoer)
        if not uid:
            raise HTTPException(422, "Vul je Deezer-gebruikers-ID of de link naar je profiel in.")

        def taak(voortgang):
            with db.verbind(s.data_dir) as con:
                uit = bibliotheek.importeer_profiel(con, uid, voortgang)
                db.zet_instelling(con, "kandidaten_vuil", True)
                return uit

        if not werker.start_taak("deezer", taak):
            raise HTTPException(409, "Er loopt al een import.")
        return {"gestart": True, "id": uid}

    @app.post("/api/bibliotheek/lastfm")
    def bib_lastfm(body: DeezerProfiel, _: str = Depends(require_user)):
        if not bronnen.lastfm_kan():
            raise HTTPException(503, "Last.fm staat uit: zet KN_LASTFM_KEY in .env.")
        naam = bibliotheek.lastfm_naam(body.invoer)
        if not naam:
            raise HTTPException(422, "Vul je Last.fm-gebruikersnaam of de link naar je profiel in.")

        def taak(voortgang):
            with db.verbind(s.data_dir) as con:
                uit = bibliotheek.importeer_lastfm(con, naam, voortgang)
                db.zet_instelling(con, "kandidaten_vuil", True)
                return uit

        if not werker.start_taak("lastfm", taak):
            raise HTTPException(409, "Er loopt al een import.")
        return {"gestart": True, "naam": naam}

    @app.post("/api/bibliotheek/export")
    async def bib_export(bestand: UploadFile = File(...), _: str = Depends(require_user)):
        inhoud = await bestand.read()
        if len(inhoud) > 100_000_000:
            raise HTTPException(413, "Bestand te groot (max. 100 MB).")
        try:
            with db.verbind(s.data_dir) as con:
                uit = bibliotheek.importeer_export(con, bestand.filename or "export.xlsx", inhoud)
        except (ValueError, KeyError) as exc:
            raise HTTPException(422, f"Kon het bestand niet lezen: {exc}") from exc
        except Exception as exc:  # zipfile/openpyxl-fouten bij een kapot bestand
            raise HTTPException(422, f"Kon het bestand niet lezen ({type(exc).__name__}).") from exc
        finally:
            del inhoud  # de export zelf bewaren we niet
        werker.wek()
        return uit

    @app.post("/api/bibliotheek/opnieuw")
    def bib_opnieuw(_: str = Depends(require_user)):
        """Mislukte koppelingen, verrijkingen en analyses nog eens proberen."""
        with db.verbind(s.data_dir) as con:
            a = con.execute("UPDATE import_rij SET status='open' WHERE status='onbekend'").rowcount
            b = con.execute("UPDATE track SET verrijkt=0 WHERE verrijkt=-1").rowcount
            c = con.execute("DELETE FROM analyse WHERE status='fout'").rowcount
        werker.wek()
        return {"koppelen": a, "verrijken": b, "analyseren": c}

    @app.get("/api/bibliotheek/lijsten")
    def bib_lijsten(_: str = Depends(require_user)):
        with db.verbind(s.data_dir) as con:
            return {"lijsten": bibliotheek.lijsten(con)}

    @app.get("/api/bibliotheek/tracks")
    def bib_tracks(lijst: int | None = None, _: str = Depends(require_user)):
        with db.verbind(s.data_dir) as con:
            ts = bibliotheek.tracks(con, lijst=lijst)
        for t in ts:
            t["camelot"] = aanbevelingen.camelot(t["toon"], t["modus"]) if (t["toon_zeker"] or 0) >= 0.5 else None
        return {"nummers": ts}

    @app.get("/api/bibliotheek/profiel")
    def bib_profiel(_: str = Depends(require_user)):
        with db.verbind(s.data_dir) as con:
            return bibliotheek.profiel(con)

    def _nummer(con, track_id: int) -> dict:
        ts = bibliotheek.tracks(con, alleen_bib=False, ids=[track_id])
        if not ts:
            t = bronnen.track_ruw(track_id)
            if not t:
                raise HTTPException(404, "Onbekend nummer")
            bibliotheek.bewaar_track(con, bronnen.volledig(t))
            ts = bibliotheek.tracks(con, alleen_bib=False, ids=[track_id])
        t = ts[0]
        t["in_bibliotheek"] = bool(t["lijsten"]) or t["beurten"] > 0
        t["camelot"] = aanbevelingen.camelot(t["toon"], t["modus"]) if (t["toon_zeker"] or 0) >= 0.5 else None
        naam, les = None, None
        if t["progressie"]:
            naam, les = analyse_kern.BEKEND.get(tuple(t["progressie"].split("–")), (None, None))
        t["progressie_naam"], t["progressie_les"] = naam, les
        o = con.execute("SELECT soort FROM oordeel WHERE track_id=?", (track_id,)).fetchone()
        t["oordeel"] = o[0] if o else None
        t["analyse_kan"] = analyse.beschikbaar()
        return t

    @app.get("/api/bibliotheek/nummer/{track_id}")
    def bib_nummer(track_id: int, _: str = Depends(require_user)):
        try:
            with db.verbind(s.data_dir) as con:
                return _nummer(con, track_id)
        except bronnen.BronFout as exc:
            raise HTTPException(502, str(exc)) from exc

    @app.post("/api/bibliotheek/nummer/{track_id}/analyse")
    def bib_analyse(track_id: int, _: str = Depends(require_user)):
        """Nu meteen analyseren (en verrijken als dat nog niet gebeurd is). Duurt een paar seconden."""
        if not analyse.beschikbaar():
            raise HTTPException(503, "Audio-analyse is op deze server niet beschikbaar (essentia ontbreekt).")
        try:
            with db.verbind(s.data_dir) as con:
                _nummer(con, track_id)
                con.commit()
                if con.execute("SELECT verrijkt FROM track WHERE id=?", (track_id,)).fetchone()[0] == 0:
                    werker.verrijk(con, track_id)
                    con.commit()
                werker.analyseer(con, track_id)
                return _nummer(con, track_id)
        except bronnen.BronFout as exc:
            raise HTTPException(502, str(exc)) from exc

    @app.post("/api/bibliotheek/nummer/{track_id}/taal")
    def bib_taal(track_id: int, body: EigenTaal, _: str = Depends(require_user)):
        with db.verbind(s.data_dir) as con:
            if body.taal:
                con.execute("UPDATE track SET taal=?, taal_bron='eigen', taal_zeker=1 WHERE id=?",
                            (body.taal, track_id))
            else:
                con.execute("UPDATE track SET taal_bron=NULL, verrijkt=0 WHERE id=?", (track_id,))
        werker.wek()
        return {"ok": True}

    # ---------- Ontdekken ----------
    @app.get("/api/ontdek")
    def ontdek(taal: str | None = None, genre: str | None = None, decennium: int | None = None,
               camelot: str | None = None, tempo_min: float | None = None, tempo_max: float | None = None,
               _: str = Depends(require_user)):
        with db.verbind(s.data_dir) as con:
            uit = aanbevelingen.lijst(con, taal or None, genre or None, decennium, camelot or None,
                                      tempo_min, tempo_max)
            uit["berekend"] = db.instelling(con, "kandidaten_t", 0)
            uit["vuil"] = db.instelling(con, "kandidaten_vuil", False)
        return uit

    @app.post("/api/ontdek/ververs")
    def ontdek_ververs(_: str = Depends(require_user)):
        with db.verbind(s.data_dir) as con:
            db.zet_instelling(con, "kandidaten_vuil", True)
            db.zet_instelling(con, "kandidaten_t", 0)
        werker.wek()
        return {"ok": True}

    @app.post("/api/ontdek/{track_id}")
    def ontdek_oordeel(track_id: int, body: Oordeel, _: str = Depends(require_user)):
        if body.soort not in ("like", "skip", "wis"):
            raise HTTPException(422, "soort: like, skip of wis")
        with db.verbind(s.data_dir) as con:
            if body.soort == "wis":
                aanbevelingen.wis_oordeel(con, track_id)
            else:
                aanbevelingen.oordeel(con, track_id, body.soort)
        werker.wek()
        return {"ok": True}

    # ---------- Kaarten naar Wunderkammer (fase 6) ----------
    @app.post("/api/kaarten/wunderkammer")
    def kaarten_wk(body: Kaarten, _: str = Depends(require_user)):
        if body.formaat != "knuckles-kaarten/1":
            raise HTTPException(422, "Onbekend formaat")
        if len(s.kalk_token) < 24:
            raise HTTPException(503, "Wunderkammer is niet gekoppeld: zet KN_KALK_TOKEN (de WK_API_TOKEN daar).")
        try:
            r = httpx.post(s.wk_inbox_url, json={"items": body.items, "domain": "muziek", "source": "knuckles"},
                           headers={"Authorization": f"Bearer {s.kalk_token}"}, timeout=30)
        except httpx.HTTPError as exc:
            raise HTTPException(502, f"Wunderkammer is niet bereikbaar: {exc}") from exc
        if r.status_code >= 400:
            raise HTTPException(502, f"Wunderkammer weigerde de kaarten (HTTP {r.status_code}).")
        return r.json()

    static = s.static_dir

    @app.api_route("/{pad:path}", methods=["GET", "HEAD"])
    def spa(pad: str):
        if pad.startswith("api/"):
            raise HTTPException(404)
        if static.exists():
            bestand = (static / pad).resolve()
            if pad and bestand.is_file() and static.resolve() in bestand.parents:
                headers = {}
                if pad.startswith("_app/immutable/"):
                    headers["Cache-Control"] = "public, max-age=31536000, immutable"
                elif pad in ("service-worker.js", "manifest.webmanifest"):
                    headers["Cache-Control"] = "no-cache"
                return FileResponse(bestand, headers=headers)
            index = static / "index.html"
            if index.exists():
                return FileResponse(index, headers={"Cache-Control": "no-cache"})
        return Response("Frontend niet gebouwd (cd frontend && npm run build).", media_type="text/plain")

    return app


app = create_app()
