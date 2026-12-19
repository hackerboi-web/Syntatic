"""Runtime settings, read once from the environment."""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _flag(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    secret_key: str = field(default_factory=lambda: os.environ.get("SECRET_KEY") or secrets.token_hex(32))
    debug: bool = field(default_factory=lambda: _flag("FLASK_DEBUG"))
    database_path: Path = field(default_factory=lambda: Path(os.environ.get("DATABASE_PATH", ROOT / "instance" / "syntatic.db")))
    discord_invite: str = field(default_factory=lambda: os.environ.get("DISCORD_INVITE", "https://discord.gg/your-invite"))
    support_webhook: str = field(default_factory=lambda: os.environ.get("SUPPORT_WEBHOOK", ""))
    order_webhook: str = field(default_factory=lambda: os.environ.get("ORDER_WEBHOOK", ""))
    site_url: str = field(default_factory=lambda: os.environ.get("SITE_URL", "").rstrip("/"))
    secure_cookies: bool = field(default_factory=lambda: _flag("SECURE_COOKIES", not _flag("FLASK_DEBUG")))
    # Shems Bar (the home bar)
    bar_admin_password: str = field(default_factory=lambda: os.environ.get("BAR_ADMIN_PASSWORD", ""))
    bar_admin_path: str = field(default_factory=lambda: "/" + os.environ.get("BAR_ADMIN_PATH", "/shems/bar/admin").strip("/"))
    bar_pay_methods: str = field(default_factory=lambda: os.environ.get("BAR_PAY_METHODS", "Cash,Bank transfer,Put it on my tab"))
    bar_pay_note: str = field(default_factory=lambda: os.environ.get("BAR_PAY_NOTE", ""))
    bar_webhook: str = field(default_factory=lambda: os.environ.get("BAR_WEBHOOK", "") or os.environ.get("ORDER_WEBHOOK", ""))
    bar_rotate_minutes: int = field(default_factory=lambda: int(os.environ.get("BAR_ROTATE_MINUTES", "180")))
    bar_picks: int = field(default_factory=lambda: int(os.environ.get("BAR_PICKS", "4")))
