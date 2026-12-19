"""Registration, login and logout."""
from __future__ import annotations

import re
import sqlite3
import time

from flask import Blueprint, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from ..db import get_db
from .helpers import limited

bp = Blueprint("auth", __name__)
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s]{2,}$")
DUMMY_HASH = generate_password_hash("not-a-real-password")  # equalises timing for unknown emails


def _safe_next(value: str | None) -> str:
    return value if value and value.startswith("/") and not value.startswith("//") else "/"


def _render(mode: str, error: str | None = None, status: int = 200):
    return render_template("pages/login.html", page="login", page_title="Log in", description="Log in or create a Syntatic account.",
                           mode=mode, error=error, next=_safe_next(request.values.get("next"))), status


@bp.route("/login", methods=["GET", "POST"])
def login():
    mode = "register" if request.values.get("mode") == "register" else "login"
    if request.method == "GET":
        return _render(mode)

    if limited(f"auth:{request.remote_addr}", 20, 900):
        return _render(mode, "Too many attempts. Try again in a few minutes.", 429)

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    db = get_db()

    if mode == "register":
        if not EMAIL.match(email) or not (8 <= len(password) <= 200):
            return _render(mode, "Use a valid email and a password of 8 or more characters.", 400)
        try:
            cur = db.execute("INSERT INTO users(email,name,pw,created) VALUES(?,?,?,?)",
                             (email, request.form.get("name", "").strip()[:60], generate_password_hash(password), time.time()))
            db.commit()
        except sqlite3.IntegrityError:
            return _render(mode, "That email is already registered. Try logging in.", 400)
        user_id = cur.lastrowid
    else:
        row = db.execute("SELECT id, pw FROM users WHERE email=?", (email,)).fetchone()
        ok = check_password_hash(row["pw"] if row else DUMMY_HASH, password)
        if not row or not ok:
            return _render(mode, "Wrong email or password.", 400)
        user_id = row["id"]

    csrf = session.get("csrf")
    session.clear()                 # new session on privilege change
    session["csrf"], session["uid"] = csrf, user_id
    session.permanent = True
    return redirect(_safe_next(request.values.get("next")))


@bp.post("/logout")
def logout():
    csrf = session.get("csrf")
    session.clear()
    session["csrf"] = csrf
    return redirect("/")
