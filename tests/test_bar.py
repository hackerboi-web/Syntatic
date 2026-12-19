import pytest

from app import bar
from app.db import connect


@pytest.fixture()
def bar_app(app):
    app.config["BAR_ADMIN_PASSWORD"] = "letmein"
    return app


@pytest.fixture()
def bc(bar_app):
    return bar_app.test_client()


def tok(c):
    import re
    return {"X-CSRF-Token": re.search(r'name="csrf-token" content="([^"]+)"', c.get("/").get_data(as_text=True)).group(1)}


def admin(c):
    h = tok(c)
    assert c.post("/api/bar/admin/login", json={"password": "letmein"}, headers=h).status_code == 200
    return h


def first_item(c):
    return c.get("/api/bar/menu").get_json()["items"][0]


def test_page_is_private_and_closed_by_default(bc):
    r = bc.get("/shems/bar")
    html = r.get_data(as_text=True)
    assert r.status_code == 200 and r.headers["X-Robots-Tag"].startswith("noindex")
    assert 'class="closed-veil on"' in html and "inert" in html
    for path in ("/", "/shems/cards", "/booth", "/sitemap.xml"):
        body = bc.get(path).get_data(as_text=True)
        assert "/shems/bar" not in body, path
    assert "Disallow: /shems/bar" in bc.get("/robots.txt").get_data(as_text=True)


def test_closed_bar_rejects_orders(bc):
    h = tok(bc)
    r = bc.post("/api/bar/order", json={"name": "A", "pay": "Cash", "items": [{"id": first_item(bc)["id"], "qty": 1}]}, headers=h)
    assert r.status_code == 409 and "closed" in r.get_json()["error"]


def test_admin_requires_password(bc, bar_app):
    h = tok(bc)
    assert bc.get("/api/bar/admin/state").status_code == 401
    assert bc.post("/api/bar/admin/open", json={"open": True}, headers=h).status_code == 401
    assert bc.post("/api/bar/admin/login", json={"password": "nope"}, headers=h).status_code == 401
    assert "Password" in bc.get("/shems/bar/admin").get_data(as_text=True)   # login form, no controls
    assert "open-switch" not in bc.get("/shems/bar/admin").get_data(as_text=True)


def test_admin_disabled_without_password(app):
    app.config["BAR_ADMIN_PASSWORD"] = ""
    c = app.test_client()
    assert c.get("/shems/bar/admin").status_code == 404
    assert c.post("/api/bar/admin/login", json={"password": ""}, headers=tok(c)).status_code == 401


def test_open_order_and_stock(bc):
    h = admin(bc)
    assert bc.post("/api/bar/admin/open", json={"open": True}, headers=h).get_json()["open"] is True
    assert "open-switch" in bc.get("/shems/bar/admin").get_data(as_text=True)
    item = first_item(bc)
    stock = next(i for i in bc.get("/api/bar/admin/state").get_json()["items"] if i["id"] == item["id"])["stock"]
    r = bc.post("/api/bar/order", json={"name": "Sam", "pay": "Cash", "items": [{"id": item["id"], "qty": 2}]}, headers=h)
    assert r.status_code == 200 and r.get_json()["total"] == item["price"] * 2
    after = next(i for i in bc.get("/api/bar/admin/state").get_json()["items"] if i["id"] == item["id"])["stock"]
    assert after == stock - 2
    status = bc.get(f"/api/bar/order/{r.get_json()['token']}").get_json()
    assert status["status"] == "new" and status["paid"] is False


def test_cannot_oversell_or_bad_input(bc):
    h = admin(bc)
    bc.post("/api/bar/admin/open", json={"open": True}, headers=h)
    item = first_item(bc)
    bc.post("/api/bar/admin/item", json={"id": item["id"], "name": item["name"], "category": item["category"], "price": 5, "stock": 1}, headers=h)
    order = lambda qty, **k: bc.post("/api/bar/order", json={"name": "A", "pay": "Cash", "items": [{"id": item["id"], "qty": qty}], **k}, headers=h)
    assert order(2).status_code == 409
    assert order(0).status_code == 400
    assert order(1, pay="Bitcoin").status_code == 400
    assert bc.post("/api/bar/order", json={"name": "", "pay": "Cash", "items": [{"id": item["id"], "qty": 1}]}, headers=h).status_code == 400
    assert order(1).status_code == 200
    assert order(1).status_code == 409                      # sold out now
    assert first_item(bc)["state"] == "out"


def test_cancel_restocks(bc):
    h = admin(bc)
    bc.post("/api/bar/admin/open", json={"open": True}, headers=h)
    item = first_item(bc)
    bc.post("/api/bar/admin/item", json={"id": item["id"], "name": item["name"], "category": item["category"], "price": 5, "stock": 3}, headers=h)
    r = bc.post("/api/bar/order", json={"name": "A", "pay": "Cash", "items": [{"id": item["id"], "qty": 3}]}, headers=h).get_json()
    oid = bc.get("/api/bar/admin/state").get_json()["orders"][0]["id"]
    assert bc.post("/api/bar/admin/order", json={"id": oid, "status": "cancelled"}, headers=h).status_code == 200
    got = next(i for i in bc.get("/api/bar/admin/state").get_json()["items"] if i["id"] == item["id"])
    assert got["stock"] == 3
    assert bc.get(f"/api/bar/order/{r['token']}").get_json()["status"] == "cancelled"


def test_recommendations_rotate_and_skip_sold_out(bar_app):
    with bar_app.app_context():
        conn = connect(bar_app.config["DATABASE"])
        a = bar.recommendations(conn, 1_000_000, 180, 4)
        assert a == bar.recommendations(conn, 1_000_100, 180, 4)            # same slot, same picks
        seen = {tuple(bar.recommendations(conn, 1_000_000 + n * 180 * 60, 180, 4)["ids"]) for n in range(8)}
        assert len(seen) > 1                                                 # picks change over time
        conn.execute("UPDATE bar_items SET stock=0 WHERE id=?", (a["ids"][0],))
        conn.execute("UPDATE bar_items SET pinned=1 WHERE id=?", (a["ids"][1],))
        conn.commit()
        b = bar.recommendations(conn, 1_000_000, 180, 4)
        assert a["ids"][0] not in b["ids"] and a["ids"][1] in b["ids"] and len(b["ids"]) == 4
        assert b["rotates_at"] > 1_000_000


def test_item_validation(bc):
    h = admin(bc)
    for bad in ({"name": "", "category": "Snacks", "price": 1}, {"name": "x", "category": "Nope", "price": 1}, {"name": "x", "category": "Snacks", "price": "abc"}, {"name": "x", "category": "Snacks", "price": 1, "stock": -3}):
        assert bc.post("/api/bar/admin/item", json=bad, headers=h).status_code == 400
    assert bc.post("/api/bar/admin/item", json={"name": "Gin", "category": "Cocktails", "price": 6.5, "stock": ""}, headers=h).status_code == 200
    assert any(i["name"] == "Gin" and i["state"] == "in" for i in bc.get("/api/bar/menu").get_json()["items"])


def test_login_rate_limited(bc):
    h = tok(bc)
    codes = [bc.post("/api/bar/admin/login", json={"password": "x"}, headers=h).status_code for _ in range(10)]
    assert 429 in codes
