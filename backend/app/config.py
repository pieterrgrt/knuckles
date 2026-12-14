"""Instellingen uit de omgeving (KN_*). Zie .env.example."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    content_dir: Path
    static_dir: Path
    password_hash: str
    session_secret: str
    cookie_secure: bool
    sso_secret: str
    sso_domain: str
    anthropic_api_key: str
    claude_model: str
    llm_budget_usd: float
    kalk_url: str
    kalk_token: str
    wk_inbox_url: str
    lastfm_key: str


@lru_cache
def get_settings() -> Settings:
    e = os.environ.get
    return Settings(
        data_dir=Path(e("KN_DATA_DIR", ROOT / "data")),
        content_dir=Path(e("KN_CONTENT_DIR", ROOT / "content")),
        static_dir=Path(e("KN_STATIC_DIR", ROOT / "frontend" / "build")),
        password_hash=e("KN_PASSWORD_HASH", ""),
        session_secret=e("KN_SESSION_SECRET", "") or "ontwikkel-sleutel-niet-voor-productie",
        cookie_secure=e("KN_COOKIE_SECURE", "0") == "1",
        sso_secret=e("KN_SSO_SECRET", ""),
        sso_domain=e("KN_SSO_DOMAIN", ""),
        anthropic_api_key=e("ANTHROPIC_API_KEY", ""),
        claude_model=e("KN_CLAUDE_MODEL", "") or "claude-opus-5-5",
        llm_budget_usd=float(e("KN_LLM_BUDGET_USD", "") or 5),
        kalk_url=e("KN_KALK_URL", "") or "https://kammer.regoort.me/api/calque/kalk/woorden",
        kalk_token=e("KN_KALK_TOKEN", ""),
        wk_inbox_url=e("KN_WK_INBOX_URL", "") or "https://kammer.regoort.me/api/inbox/import",
        lastfm_key=e("KN_LASTFM_KEY", ""),
    )
