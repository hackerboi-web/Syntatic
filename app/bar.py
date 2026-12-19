"""Shems Bar domain logic: menu, stock, orders and rotating recommendations. No Flask here."""
from __future__ import annotations

import random
import secrets
import sqlite3
import time

CATEGORIES = ["Cocktails", "Shots", "Beer and cider", "Wine and fizz", "Soft drinks", "Snacks"]
STATUSES = ("new", "preparing", "served", "cancelled")
LOW_STOCK = 5
MAX_QTY = 10
MAX_LINES = 20

SAMPLE_MENU = [  # Only inserted into an empty bar. Edit or delete in the admin page.
    ("Mojito", "Cocktails", "Rum, mint, lime and soda.", 700, 20),
    ("Espresso martini", "Cocktails", "Vodka, coffee liqueur and espresso.", 800, 15),
    ("Margarita", "Cocktails", "Tequila, lime and orange liqueur.", 750, 15),
    ("Tequila shot", "Shots", "With salt and lime.", 350, 30),
    ("Jagerbomb", "Shots", "Dropped into an energy drink.", 450, 20),
    ("Lager", "Beer and cider", "Cold bottle.", 400, 24),
    ("Cider", "Beer and cider", "Cold bottle.", 400, 24),
    ("Prosecco", "Wine and fizz", "By the glass.", 550, 12),
    ("Cola", "Soft drinks", "Can, with ice.", 150, 30),
    ("Lemonade", "Soft drinks", "Can, with ice.", 150, 30),
    ("Crisps", "Snacks", "A bag of salted crisps.", 100, 40),
    ("Nachos", "Snacks", "With cheese and salsa.", 400, 10),
]


def seed(db: sqlite3.Connection) -> None:
    if db.execute("SELECT 1 FROM bar_items LIMIT 1").fetchone():
        return
    db.executemany("INSERT INTO bar_items(name,category,description,price,stock,sort) VALUES(?,?,?,?,?,?)",
                   [(n, c, d, p, st, i) for i, (n, c, d, p, st) in enumerate(SAMPLE_MENU)])
    db.commit()


# ---------- open / closed ----------
def is_open(db: sqlite3.Connection) -> bool:
    row = db.execute("SELECT value FROM bar_state WHERE key='open'").fetchone()
    return bool(row and row["value"] == "1")


def set_open(db: sqlite3.Connection, value: bool) -> None:
    db.execute("INSERT INTO bar_state(key,value) VALUES('open',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", ("1" if value else "0",))
    db.commit()


# ---------- menu ----------
def _stock_state(stock: int | None) -> str:
    if stock is None:
        return "in"
    return "out" if stock <= 0 else "low" if stock <= LOW_STOCK else "in"


def public_item(r: sqlite3.Row) -> dict:
    state = _stock_state(r["stock"])
    return {"id": r["id"], "name": r["name"], "category": r["category"], "description": r["description"], "price": r["price"],
            "state": state, "left": r["stock"] if state == "low" else None}


def menu_items(db: sqlite3.Connection) -> list[dict]:
    rows = db.execute("SELECT * FROM bar_items WHERE active=1 ORDER BY sort, id").fetchall()
    return [public_item(r) for r in rows]


def recommendations(db: sqlite3.Connection, now: float, rotate_minutes: int, count: int) -> dict:
    """Pinned items always show. The rest rotate: same picks within a time slot, new picks each slot."""
    slot = int(now // (rotate_minutes * 60))
    rows = [r for r in db.execute("SELECT * FROM bar_items WHERE active=1 ORDER BY id") if _stock_state(r["stock"]) != "out"]
    pinned = [r["id"] for r in rows if r["pinned"]][:count]
    pool = [r["id"] for r in rows if not r["pinned"]]
    random.Random(slot).shuffle(pool)
    # keep variety: no more than two of one category where the pool allows it
    cats = {r["id"]: r["category"] for r in rows}
    picked, per = list(pinned), {}
    for i in pinned:
        per[cats[i]] = per.get(cats[i], 0) + 1
    for i in pool:
        if len(picked) >= count:
            break
        if per.get(cats[i], 0) < 2:
            picked.append(i); per[cats[i]] = per.get(cats[i], 0) + 1
    for i in pool:  # top up if the cap left gaps
        if len(picked) >= count:
            break
        if i not in picked:
            picked.append(i)
    return {"ids": picked, "rotates_at": (slot + 1) * rotate_minutes * 60}


def menu_payload(db: sqlite3.Connection, cfg, now: float | None = None) -> dict:
    now = now or time.time()
    return {"open": is_open(db), "items": menu_items(db), "categories": CATEGORIES,
            "picks": recommendations(db, now, cfg["BAR_ROTATE_MINUTES"], cfg["BAR_PICKS"]),
            "pay_methods": cfg["BAR_PAY_METHODS"], "pay_note": cfg["BAR_PAY_NOTE"], "now": int(now)}


# ---------- orders ----------
class OrderError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def place_order(db: sqlite3.Connection, *, name: str, note: str, pay: str, lines: list, pay_methods: list[str]) -> dict:
    if not is_open(db):
        raise OrderError("The bar is closed right now.", 409)
    if not name:
        raise OrderError("Add your name so we know who the order is for.")
    if pay not in pay_methods:
        raise OrderError("Choose how you will pay.")
    wanted: dict[int, int] = {}
    for ln in lines if isinstance(lines, list) else []:
        try:
            iid, qty = int(ln["id"]), int(ln["qty"])
        except (KeyError, TypeError, ValueError):
            raise OrderError("That order was not understood.")
        if not 1 <= qty <= MAX_QTY:
            raise OrderError(f"You can order 1 to {MAX_QTY} of each item.")
        wanted[iid] = wanted.get(iid, 0) + qty
    if not wanted or len(wanted) > MAX_LINES:
        raise OrderError("Add something to your order first.")
    try:
        db.execute("BEGIN IMMEDIATE")
        total, rows = 0, []
        for iid, qty in wanted.items():
            r = db.execute("SELECT * FROM bar_items WHERE id=? AND active=1", (iid,)).fetchone()
            if not r:
                raise OrderError("An item on your order is no longer on the menu.", 409)
            if r["stock"] is not None:
                if db.execute("UPDATE bar_items SET stock=stock-? WHERE id=? AND stock>=?", (qty, iid, qty)).rowcount == 0:
                    left = max(0, r["stock"])
                    raise OrderError(f"Sorry, only {left} {r['name']} left." if left else f"Sorry, {r['name']} just ran out.", 409)
            total += r["price"] * qty
            rows.append((iid, r["name"], r["price"], qty))
        now, token = time.time(), secrets.token_urlsafe(12)
        oid = db.execute("INSERT INTO bar_orders(token,name,note,pay_method,total,created,updated) VALUES(?,?,?,?,?,?,?)",
                         (token, name, note, pay, total, now, now)).lastrowid
        db.executemany("INSERT INTO bar_order_items(order_id,item_id,name,price,qty) VALUES(?,?,?,?,?)", [(oid, *r) for r in rows])
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"id": oid, "token": token, "total": total, "lines": rows}


def order_view(db: sqlite3.Connection, row: sqlite3.Row) -> dict:
    items = [dict(i) for i in db.execute("SELECT name,price,qty FROM bar_order_items WHERE order_id=?", (row["id"],))]
    return {"id": row["id"], "name": row["name"], "note": row["note"], "pay_method": row["pay_method"], "total": row["total"],
            "status": row["status"], "paid": bool(row["paid"]), "created": row["created"], "items": items}


def set_order(db: sqlite3.Connection, order_id: int, status: str | None, paid: bool | None) -> bool:
    row = db.execute("SELECT * FROM bar_orders WHERE id=?", (order_id,)).fetchone()
    if not row:
        return False
    if status and status not in STATUSES:
        raise OrderError("Unknown status.")
    if status == "cancelled" and row["status"] != "cancelled":  # put the stock back
        for it in db.execute("SELECT item_id,qty FROM bar_order_items WHERE order_id=?", (order_id,)):
            db.execute("UPDATE bar_items SET stock=stock+? WHERE id=? AND stock IS NOT NULL", (it["qty"], it["item_id"]))
    if row["status"] == "cancelled" and status and status != "cancelled":
        raise OrderError("A cancelled order cannot be reopened. Ask for a new one.")
    db.execute("UPDATE bar_orders SET status=COALESCE(?,status), paid=COALESCE(?,paid), updated=? WHERE id=?",
               (status, None if paid is None else int(paid), time.time(), order_id))
    db.commit()
    return True


def admin_orders(db: sqlite3.Connection, limit: int = 80) -> list[dict]:
    rows = db.execute("SELECT * FROM bar_orders ORDER BY created DESC LIMIT ?", (limit,)).fetchall()
    return [order_view(db, r) for r in rows]


def clean_item(d: dict) -> dict:
    name = str(d.get("name") or "").strip()[:60]
    category = str(d.get("category") or "")
    if not name:
        raise OrderError("Give the item a name.")
    if category not in CATEGORIES:
        raise OrderError("Choose a category.")
    try:
        price = round(float(d.get("price")) * 100)
    except (TypeError, ValueError):
        raise OrderError("Enter a price such as 4.50.")
    if not 0 <= price <= 100000:
        raise OrderError("That price looks wrong.")
    raw = d.get("stock")
    stock = None
    if raw not in (None, ""):
        try:
            stock = int(raw)
        except (TypeError, ValueError):
            raise OrderError("Stock must be a whole number, or empty for unlimited.")
        if not 0 <= stock <= 100000:
            raise OrderError("Stock must be between 0 and 100000.")
    return {"name": name, "category": category, "description": str(d.get("description") or "").strip()[:140], "price": price,
            "stock": stock, "active": 1 if d.get("active", True) else 0, "pinned": 1 if d.get("pinned") else 0}
