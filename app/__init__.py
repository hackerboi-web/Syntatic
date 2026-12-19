"""Syntatic: application factory."""
from __future__ import annotations

import hashlib
import logging
import os
from datetime import timedelta
from pathlib import Path

from markupsafe import Markup, escape
from flask import Flask, url_for

from . import content, db, errors, security
from .ai.catalog import MODELS
from .ai.providers import build_providers
from .ai.registry import ModelRegistry
from .ai.service import AIService
from .settings import Settings, ROOT
from .web import api, auth, bar as bar_web, pages
from .web.helpers import current_user

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:  # python-dotenv is optional
    pass


def create_app(overrides: dict | None = None, extra_models=()) -> Flask:
    s = Settings()
    app = Flask(__name__, instance_path=str(ROOT / "instance"))
    app.config.update(
        SECRET_KEY=s.secret_key, DATABASE=s.database_path, SITE_URL=s.site_url,
        SUPPORT_WEBHOOK=s.support_webhook, ORDER_WEBHOOK=s.order_webhook,
        BAR_ADMIN_PASSWORD=s.bar_admin_password, BAR_ADMIN_PATH=s.bar_admin_path,
        BAR_PAY_METHODS=[m.strip() for m in s.bar_pay_methods.split(",") if m.strip()], BAR_PAY_NOTE=s.bar_pay_note,
        BAR_WEBHOOK=s.bar_webhook, BAR_ROTATE_MINUTES=max(5, s.bar_rotate_minutes), BAR_PICKS=max(1, s.bar_picks),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=s.secure_cookies,
        PERMANENT_SESSION_LIFETIME=timedelta(days=30), MAX_CONTENT_LENGTH=30 * 1024 * 1024,
        SEND_FILE_MAX_AGE_DEFAULT=timedelta(days=365), JSON_SORT_KEYS=False,
    )
    app.config.update(overrides or {})
    logging.basicConfig(level=logging.INFO if not s.debug else logging.DEBUG)

    db.init_app(app)
    security.init_app(app)
    errors.init_app(app)

    registry = ModelRegistry([*MODELS, *extra_models], build_providers())
    app.extensions["registry"] = registry
    app.extensions["ai"] = AIService(registry)

    for bp in (pages.bp, auth.bp, api.bp, bar_web.bp):
        app.register_blueprint(bp)

    bar_web.init_app(app)
    _template_globals(app, s)
    _cli(app)
    return app


def _asset_version(app: Flask, filename: str) -> str:
    path = Path(app.static_folder) / filename
    try:
        return hashlib.md5(path.read_bytes()).hexdigest()[:8]
    except OSError:
        return "0"


def _template_globals(app: Flask, s: Settings) -> None:
    cache: dict[str, str] = {}

    def asset(filename: str) -> str:
        """URL for a static file with a content hash, so browsers refetch only on change."""
        if app.debug or filename not in cache:
            cache[filename] = _asset_version(app, filename)
        return url_for("static", filename=filename, v=cache[filename])

    def icon(name: str, cls: str = "") -> Markup:
        """Inline SVG from the icon sprite: {{ icon('bot', 'i-lg') }}."""
        return Markup(f'<svg class="i {escape(cls)}" aria-hidden="true" focusable="false"><use href="{asset("img/icons.svg")}#{escape(name)}"/></svg>')

    app.jinja_env.globals["icon"] = icon

    @app.context_processor
    def inject():
        registry: ModelRegistry = app.extensions["registry"]
        return {
            "asset": asset, "site": content.SITE, "nav": content.NAV, "user": current_user(),
            "discord_url": s.discord_invite, "registry": registry, "models": registry.all(),
            "pub": registry.public_map(),
        }


def _cli(app: Flask) -> None:
    import click

    @app.cli.command("set-plan")
    @click.argument("email")
    @click.argument("plan", type=click.Choice(["free", "plus", "pro"]))
    def set_plan(email: str, plan: str) -> None:
        """Change a user's plan: flask --app wsgi set-plan you@example.com plus"""
        conn = db.connect(app.config["DATABASE"])
        n = conn.execute("UPDATE users SET plan=? WHERE email=?", (plan, email.lower())).rowcount
        conn.commit()
        click.echo("Updated." if n else "No user with that email.")

    @app.cli.command("messages")
    @click.option("--kind", type=click.Choice(["support", "order", "cards", "booth", "creations"]), default=None)
    def messages(kind: str | None) -> None:
        """List stored support messages, bot orders and enquiries."""
        conn = db.connect(app.config["DATABASE"])
        q, args = ("SELECT * FROM messages ORDER BY created DESC LIMIT 50", ()) if not kind else \
                  ("SELECT * FROM messages WHERE kind=? ORDER BY created DESC LIMIT 50", (kind,))
        for r in conn.execute(q, args):
            click.echo(f"[{r['kind']}] {r['name']} <{r['contact']}>\n{r['body']}\n")
