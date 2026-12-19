"""SQLite access with tiny versioned migrations."""
from __future__ import annotations

import sqlite3
import time
from typing import Any

from flask import Flask, g, current_app

MIGRATIONS = [
    """CREATE TABLE users(
         id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL DEFAULT '',
         pw TEXT NOT NULL, plan TEXT NOT NULL DEFAULT 'free', created REAL NOT NULL);
       CREATE TABLE messages(
         id INTEGER PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL, contact TEXT NOT NULL,
         body TEXT NOT NULL, created REAL NOT NULL);""",
    """CREATE TABLE bar_items(
         id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
         price INTEGER NOT NULL, stock INTEGER, active INTEGER NOT NULL DEFAULT 1, pinned INTEGER NOT NULL DEFAULT 0,
         sort INTEGER NOT NULL DEFAULT 0);
       CREATE TABLE bar_orders(
         id INTEGER PRIMARY KEY, token TEXT UNIQUE NOT NULL, name TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
         pay_method TEXT NOT NULL, total INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'new',
         paid INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL, updated REAL NOT NULL);
       CREATE TABLE bar_order_items(
         order_id INTEGER NOT NULL REFERENCES bar_orders(id) ON DELETE CASCADE, item_id INTEGER,
         name TEXT NOT NULL, price INTEGER NOT NULL, qty INTEGER NOT NULL);
       CREATE TABLE bar_state(key TEXT PRIMARY KEY, value TEXT NOT NULL);""",
    # Add new migrations here as extra strings. Never edit an earlier one.
]


def connect(path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def migrate(conn: sqlite3.Connection) -> None:
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for i, script in enumerate(MIGRATIONS[version:], start=version + 1):
        conn.executescript(script)
        conn.execute(f"PRAGMA user_version={i}")
    conn.commit()


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def init_app(app: Flask) -> None:
    path = app.config["DATABASE"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as conn:
        migrate(conn)

    @app.teardown_appcontext
    def _close(_exc: Any) -> None:
        conn = g.pop("db", None)
        if conn is not None:
            conn.close()


def save_message(kind: str, name: str, contact: str, body: str) -> None:
    db = get_db()
    db.execute("INSERT INTO messages(kind,name,contact,body,created) VALUES(?,?,?,?,?)", (kind, name, contact, body, time.time()))
    db.commit()
