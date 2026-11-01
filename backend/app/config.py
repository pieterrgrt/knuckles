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
    )
