"""Knuckles: API + statische PWA."""

from __future__ import annotations

import time

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.sessions import SessionMiddleware

from . import bronnen, content, db, sso, taal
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


_pogingen: dict[str, list[float]] = {}


def _te_vaak(ip: str) -> bool:
    nu = time.time()
    lijst = [t for t in _pogingen.get(ip, []) if nu - t < 600]
    _pogingen[ip] = lijst
    return len(lijst) >= 10


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title="Knuckles", docs_url=None, redoc_url=None, openapi_url=None)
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
