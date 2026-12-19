import pytest

from app import content


@pytest.mark.parametrize("path", ["/", *content.PAGES, "/login", "/offline", "/orbitix/models/core", "/sitemap.xml", "/robots.txt", "/manifest.webmanifest", "/sw.js"])
def test_pages_render(client, path):
    assert client.get(path).status_code == 200


def test_404_page(client):
    r = client.get("/nope")
    assert r.status_code == 404 and b"404" in r.data


def test_security_headers(client):
    r = client.get("/")
    assert "script-src 'self'" in r.headers["Content-Security-Policy"]
    assert r.headers["X-Frame-Options"] == "DENY"


def test_no_inline_scripts(client):
    html = client.get("/orbitix/advanced").get_data(as_text=True)
    assert "<script>" not in html  # CSP forbids them; JSON data blocks use type=application/json


def test_provider_details_never_leak(client):
    body = client.get("/api/models").get_data(as_text=True) + client.get("/orbitix/chat").get_data(as_text=True)
    for secret in ("llama-3", "gpt-oss", "orpheus", "whisper-large", "groq", "qwen"):
        assert secret not in body.lower()


def test_login_flow(client, csrf):
    r = client.post("/login", data={"mode": "register", "email": "a@b.co", "password": "password123", "csrf_token": csrf["X-CSRF-Token"]})
    assert r.status_code == 302
    assert b"a@b.co" in client.get("/").data
    client.post("/logout", data={"csrf_token": csrf["X-CSRF-Token"]})
    r = client.post("/login", data={"email": "a@b.co", "password": "wrong-password", "csrf_token": csrf["X-CSRF-Token"]})
    assert r.status_code == 400


def test_csrf_required(client):
    assert client.post("/api/support", json={"name": "a", "contact": "b", "message": "c"}).status_code in (400, 403)


def test_support_form(client, csrf):
    r = client.post("/api/support", json={"name": "a", "contact": "b", "message": "c"}, headers=csrf)
    assert r.status_code == 200 and r.json["ok"]


def test_safe_next_redirect(client, csrf):
    r = client.post("/login", data={"mode": "register", "email": "x@y.co", "password": "password123", "next": "//evil.com", "csrf_token": csrf["X-CSRF-Token"]})
    assert r.headers["Location"] == "/"


def test_shems_cards_full_name(client):
    assert b"Shems Cards and Invitations" in client.get("/shems/cards").data


def test_booth_page_has_real_offering(client):
    body = client.get("/booth").get_data(as_text=True)
    for text in ("Selfie pod", "Seated booth", "Standing booth", "Candyfloss", "USB stick", "Guest book", "Minimum hire is 2 hours"):
        assert text in body


def test_creations_page(client):
    body = client.get("/naylorized").get_data(as_text=True)
    assert "Naylorized Creations" in body and "Coasters" in body and "Sublimation" in body and "Engraving" in body


def test_old_booth_urls_redirect(client):
    for old, new in (("/booth/gallery", "/booth"), ("/booth/info", "/booth"), ("/shems/cards/docs", "/shems/cards")):
        r = client.get(old)
        assert r.status_code == 301 and r.headers["Location"].endswith(new)


@pytest.mark.parametrize("topic", ["cards", "booth", "creations"])
def test_enquiry_saved(client, csrf, app, topic):
    r = client.post("/api/enquiry", json={"topic": topic, "name": "Sam", "contact": "sam@x.co", "details": "Hello",
                                          "addons": "USB stick, Guest book", "option": "Seated booth"}, headers=csrf)
    assert r.status_code == 200
    import sqlite3
    row = sqlite3.connect(app.config["DATABASE"]).execute("SELECT kind, body FROM messages WHERE kind=?", (topic,)).fetchone()
    assert row and "Hello" in row[1]


def test_enquiry_validation(client, csrf):
    assert client.post("/api/enquiry", json={"topic": "nope", "name": "a", "contact": "b"}, headers=csrf).status_code == 400
    assert client.post("/api/enquiry", json={"topic": "booth", "name": "", "contact": "b"}, headers=csrf).status_code == 400
