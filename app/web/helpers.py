"""Small helpers shared by blueprints."""
from __future__ import annotations

import time

from flask import current_app, g, request, session

from ..db import get_db


def current_user():
    """The logged-in user row, cached per request."""
    if "user" not in g:
        uid = session.get("uid")
        g.user = get_db().execute("SELECT id,email,name,plan FROM users WHERE id=?", (uid,)).fetchone() if uid else None
    return g.user


def client_key() -> tuple[str, str]:
    """(rate-limit key, plan) for the current visitor."""
    user = current_user()
    if user:
        return f"u{user['id']}", user["plan"]
    fwd = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    return f"ip{fwd or request.remote_addr}", "guest"


def limited(key: str, limit: int, window: int = 3600) -> bool:
    return current_app.extensions["limiter"].hit(key, limit, window)


def notify(webhook_url: str, content: str) -> bool:
    """Best-effort Discord webhook message."""
    if not webhook_url:
        return False
    import requests
    try:
        requests.post(webhook_url, json={"content": content[:1900], "allowed_mentions": {"parse": []}}, timeout=8)
        return True
    except requests.RequestException:
        current_app.logger.warning("Webhook delivery failed")
        return False
