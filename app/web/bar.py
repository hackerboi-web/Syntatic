"""Shems Bar endpoints: public menu and ordering, plus the password-protected admin."""
from __future__ import annotations

import hmac
import time
from functools import wraps

from flask import Blueprint, Flask, Response, current_app, jsonify, render_template, request, session

from .. import bar
from ..db import connect, get_db
from .helpers import limited, notify

bp = Blueprint("bar", __name__, url_prefix="/api/bar")


def init_app(app: Flask) -> None:
    with connect(app.config["DATABASE"]) as conn:
        bar.seed(conn)

    def admin_page() -> Response:
        if not app.config["BAR_ADMIN_PASSWORD"]:
            return Response("Not found", 404)
        resp = Response(render_template("pages/bar_admin.html", page="bar_admin", page_title="Bar admin",
                                        description="Private.", noindex=True, is_admin=bool(session.get("bar_admin")),
                                        categories=bar.CATEGORIES, statuses=bar.STATUSES))
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    app.add_url_rule(app.config["BAR_ADMIN_PATH"], endpoint="bar_admin_page", view_func=admin_page)


def _json() -> dict:
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}


@bp.errorhandler(bar.OrderError)
def order_error(exc: bar.OrderError):
    return jsonify(error=str(exc)), exc.status


def admin_only(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not current_app.config["BAR_ADMIN_PASSWORD"] or not session.get("bar_admin"):
            return jsonify(error="Admin login required."), 401
        return fn(*a, **kw)
    return wrapper


def _money(p: int) -> str:
    return f"£{p / 100:.2f}"


# ---------- public ----------
@bp.get("/menu")
def menu():
    resp = jsonify(bar.menu_payload(get_db(), current_app.config))
    resp.headers["Cache-Control"] = "no-store"
    return resp


@bp.post("/order")
def order():
    d = _json()
    ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote_addr
    if limited(f"bar-order:{ip}", 20):
        raise bar.OrderError("Too many orders. Give it a few minutes.", 429)
    placed = bar.place_order(get_db(), name=str(d.get("name") or "").strip()[:40], note=str(d.get("note") or "").strip()[:200],
                             pay=str(d.get("pay") or ""), lines=d.get("items"), pay_methods=current_app.config["BAR_PAY_METHODS"])
    lines = ", ".join(f"{q}x {n}" for _i, n, _p, q in placed["lines"])
    notify(current_app.config["BAR_WEBHOOK"], f"**Bar order #{placed['id']}** for **{d.get('name')}**: {lines} ({_money(placed['total'])}, {d.get('pay')})")
    return jsonify(token=placed["token"], id=placed["id"], total=placed["total"])


@bp.get("/order/<token>")
def order_status(token: str):
    row = get_db().execute("SELECT * FROM bar_orders WHERE token=?", (token,)).fetchone()
    if not row:
        return jsonify(error="Order not found."), 404
    v = bar.order_view(get_db(), row)
    resp = jsonify({k: v[k] for k in ("id", "status", "paid", "total", "pay_method", "items", "name")})
    resp.headers["Cache-Control"] = "no-store"
    return resp


# ---------- admin ----------
@bp.post("/admin/login")
def login():
    ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote_addr
    if limited(f"bar-login:{ip}", 8, 900):
        raise bar.OrderError("Too many attempts. Wait 15 minutes.", 429)
    expected = current_app.config["BAR_ADMIN_PASSWORD"]
    given = str(_json().get("password") or "")
    if not expected or not hmac.compare_digest(given.encode(), expected.encode()):
        time.sleep(0.4)
        raise bar.OrderError("Wrong password.", 401)
    session["bar_admin"] = True
    return jsonify(ok=True)


@bp.post("/admin/logout")
def logout():
    session.pop("bar_admin", None)
    return jsonify(ok=True)


@bp.get("/admin/state")
@admin_only
def admin_state():
    db = get_db()
    items = [dict(r) for r in db.execute("SELECT * FROM bar_items ORDER BY sort, id")]
    resp = jsonify(open=bar.is_open(db), items=items, orders=bar.admin_orders(db),
                   picks=bar.recommendations(db, time.time(), current_app.config["BAR_ROTATE_MINUTES"], current_app.config["BAR_PICKS"]))
    resp.headers["Cache-Control"] = "no-store"
    return resp


@bp.post("/admin/open")
@admin_only
def admin_open():
    bar.set_open(get_db(), bool(_json().get("open")))
    return jsonify(open=bar.is_open(get_db()))


@bp.post("/admin/order")
@admin_only
def admin_order():
    d = _json()
    paid = d.get("paid")
    if not bar.set_order(get_db(), int(d.get("id") or 0), d.get("status"), None if paid is None else bool(paid)):
        return jsonify(error="Order not found."), 404
    return jsonify(ok=True)


@bp.post("/admin/item")
@admin_only
def admin_item():
    d = _json()
    f = bar.clean_item(d)
    db = get_db()
    if d.get("id"):
        n = db.execute("UPDATE bar_items SET name=?,category=?,description=?,price=?,stock=?,active=?,pinned=? WHERE id=?",
                       (f["name"], f["category"], f["description"], f["price"], f["stock"], f["active"], f["pinned"], int(d["id"]))).rowcount
        if not n:
            return jsonify(error="Item not found."), 404
    else:
        nxt = db.execute("SELECT COALESCE(MAX(sort),0)+1 FROM bar_items").fetchone()[0]
        db.execute("INSERT INTO bar_items(name,category,description,price,stock,active,pinned,sort) VALUES(?,?,?,?,?,?,?,?)",
                   (f["name"], f["category"], f["description"], f["price"], f["stock"], f["active"], f["pinned"], nxt))
    db.commit()
    return jsonify(ok=True)


@bp.post("/admin/item/delete")
@admin_only
def admin_item_delete():
    db = get_db()
    db.execute("DELETE FROM bar_items WHERE id=?", (int(_json().get("id") or 0),))
    db.commit()
    return jsonify(ok=True)
