"""Inloggen: één eigenaar, wachtwoord-hash (scrypt, stdlib) uit .env, zelfde formaat als Wunderkammer.
Sessie in een getekende cookie; daarnaast de gedeelde `regoort_sso`-cookie (zie sso.py)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re

from fastapi import HTTPException, Request

N, R, P = 2**14, 8, 1
EIGENAAR = "pieter"


def hash_password(pw: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.scrypt(pw.encode(), salt=salt, n=N, r=R, p=P)
    # ':' als scheiding: '$' zou docker compose in .env als variabele lezen
    return f"scrypt:{N}:{R}:{P}:{base64.b64encode(salt).decode()}:{base64.b64encode(dk).decode()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt, dk = re.split(r"[:$]", stored)
    except ValueError:
        return False
    if algo != "scrypt":
        return False
    calc = hashlib.scrypt(pw.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p))
    return hmac.compare_digest(calc, base64.b64decode(dk))


def require_user(request: Request) -> str:
    if request.session.get("user") != EIGENAAR:
        raise HTTPException(status_code=401, detail="Niet ingelogd")
    return EIGENAAR
