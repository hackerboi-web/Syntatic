"""HTML pages."""
from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, Response, abort, current_app, redirect, render_template, request, url_for

from .. import bar, content
from ..db import get_db
from ..ai.registry import Kind

bp = Blueprint("pages", __name__)

EXTRA_CONTEXT = {
    "pricing": lambda: {"plans": content.PLANS, "limits": content.LIMITS},
    "roblox": lambda: {"items": content.ROBLOX},
    "faq": lambda: {"faq": content.FAQ},
    "advanced": lambda: {"systems": {s.slug: s.instructions() for s in current_app.extensions["registry"].all() if s.is_chat and s.enabled}},
    "cards": lambda: {"c": content.CARDS, "payment_note": content.PAYMENT_NOTE},
    "booth": lambda: {"c": content.BOOTH, "payment_note": content.PAYMENT_NOTE},
    "creations": lambda: {"c": content.CREATIONS, "payment_note": content.PAYMENT_NOTE},
    "bar": lambda: {"bar_data": bar.menu_payload(get_db(), current_app.config), "bar_open": bar.is_open(get_db())},
    "order": lambda: {"bot_types": content.BOT_TYPES},
}


@bp.get("/")
def index():
    return render_template("index.html", page="home", page_title="Home", description=content.SITE["description"])


def _register_pages() -> None:
    for path, (tpl, title, desc) in content.PAGES.items():
        def view(tpl=tpl, title=title, desc=desc):
            ctx = EXTRA_CONTEXT.get(tpl, lambda: {})()
            html = render_template(f"pages/{tpl}.html", page=tpl, page_title=title, description=desc,
                                   noindex=request.path in content.PRIVATE_PATHS, **ctx)
            resp = Response(html, mimetype="text/html")
            if request.path in content.PRIVATE_PATHS:
                resp.headers["X-Robots-Tag"] = "noindex, nofollow"
            return resp
        view.__name__ = f"page_{tpl}"
        bp.add_url_rule(path, view_func=view, methods=["GET"])


_register_pages()


@bp.get("/orbitix")
def orbitix_root():
    return redirect(url_for("pages.page_chat"))


for _old, _new in (("/booth/gallery", "/booth"), ("/booth/info", "/booth"), ("/shems/cards/docs", "/shems/cards"), ("/shems/bar/docs", "/shems/bar")):
    bp.add_url_rule(_old, endpoint=f"legacy{_old.replace('/', '_')}", view_func=lambda _new=_new: redirect(_new, 301))


@bp.get("/orbitix/models/<slug>")
def model_guide(slug: str):
    spec = current_app.extensions["registry"].get(slug) or abort(404)
    return render_template("pages/model.html", page="model", page_title=spec.name, description=spec.tagline, spec=spec, m=current_app.extensions["registry"].public(spec))


@bp.get("/offline")
def offline():
    return render_template("pages/offline.html", page="offline", page_title="Offline", description="You are offline.")


@bp.get("/robots.txt")
def robots():
    base = current_app.config["SITE_URL"] or request.url_root.rstrip("/")
    return Response(f"User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /shems/bar\nSitemap: {base}/sitemap.xml\n", mimetype="text/plain")


@bp.get("/sitemap.xml")
def sitemap():
    base = current_app.config["SITE_URL"] or request.url_root.rstrip("/")
    urls = ["/", *(p for p in content.PAGES if p not in content.PRIVATE_PATHS), *(f"/orbitix/models/{s.slug}" for s in current_app.extensions["registry"].all())]
    today = datetime.now(timezone.utc).date().isoformat()
    body = "".join(f"<url><loc>{base}{u}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>', mimetype="application/xml")


@bp.get("/manifest.webmanifest")
def manifest():
    return Response(render_template("manifest.json"), mimetype="application/manifest+json")


@bp.get("/sw.js")
def service_worker():
    resp = Response(render_template("sw.js"), mimetype="text/javascript")
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Cache-Control"] = "no-cache"
    return resp
