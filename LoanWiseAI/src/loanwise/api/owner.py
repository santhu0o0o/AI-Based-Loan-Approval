"""Per-visitor ownership of history records.

LoanWise has no user accounts, so each browser is identified by a random,
unguessable token kept in an ``HttpOnly`` cookie. The server issues the token
on the first ``/api/*`` request, and every history read, export and delete is
filtered by it, so a visitor can only ever see or remove their own checks.
The token is never exposed to JavaScript and is never trusted from any other
place (query string, body or header).
"""

from __future__ import annotations

import re
import secrets
from typing import Final

from flask import Flask, Response, g, request

COOKIE_NAME: Final = "loanwise_owner"
COOKIE_MAX_AGE_SECONDS: Final = 60 * 60 * 24 * 365  # one year
_TOKEN_BYTES: Final = 16
_TOKEN_RE: Final = re.compile(r"^[0-9a-f]{32}$")
_G_KEY: Final = "loanwise_owner_id"
_G_NEW_KEY: Final = "loanwise_owner_new"


def current_owner() -> str:
    """Return the owner token for the request being handled (issuing one if needed)."""
    owner = g.get(_G_KEY)
    if owner:
        return str(owner)
    raw = request.cookies.get(COOKIE_NAME, "")
    if _TOKEN_RE.fullmatch(raw):
        owner = raw
    else:
        owner = secrets.token_hex(_TOKEN_BYTES)
        setattr(g, _G_NEW_KEY, True)
    setattr(g, _G_KEY, owner)
    return owner


def register_owner_cookie(app: Flask) -> None:
    """Make sure every ``/api/*`` response carries the visitor's owner cookie."""

    @app.before_request
    def _resolve_owner() -> None:
        if request.path.startswith("/api/"):
            current_owner()

    @app.after_request
    def _set_owner_cookie(resp: Response) -> Response:
        if g.get(_G_NEW_KEY) and g.get(_G_KEY):
            resp.set_cookie(
                COOKIE_NAME,
                g.get(_G_KEY),
                max_age=COOKIE_MAX_AGE_SECONDS,
                httponly=True,
                samesite="Lax",
                secure=request.is_secure,
                path="/",
            )
        return resp
