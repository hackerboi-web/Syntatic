"""JSON and streaming endpoints."""
from __future__ import annotations

import time

from flask import Blueprint, Response, current_app, jsonify, request, stream_with_context

from .. import content
from ..ai.providers import ProviderError
from ..ai.registry import Kind
from ..db import save_message
from .helpers import client_key, current_user, limited, notify

bp = Blueprint("api", __name__, url_prefix="/api")


def ai():
    return current_app.extensions["ai"]


def _json() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@bp.errorhandler(ProviderError)
def provider_error(exc: ProviderError):
    return jsonify(error=str(exc), code=exc.status), exc.status


@bp.get("/models")
def models():
    return jsonify(models=current_app.extensions["registry"].public_map())


@bp.post("/chat")
def chat():
    d = _json()
    key, plan = client_key()
    limit = content.LIMITS.get(plan, 15)
    if limited(f"chat:{key}", limit):
        raise ProviderError(f"Hourly limit reached ({limit} messages on your plan). Try again later or see Pricing.", 429)
    stream = ai().stream_chat(d.get("model", "core"), d.get("messages"), d.get("options"),
                              d.get("system") if isinstance(d.get("system"), str) else "", current_user())
    first = next(stream, None)       # surface auth, config and provider errors before streaming begins

    def body():
        if first:
            yield first
        try:
            yield from stream
        except ProviderError as exc:
            yield f"\n\n[{exc}]"
        except Exception:
            current_app.logger.exception("stream failed")
            yield "\n\n[Connection interrupted]"

    return Response(stream_with_context(body()), mimetype="text/plain; charset=utf-8",
                    headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache, no-transform"})


@bp.post("/analyze")
def analyze():
    d = _json()
    key, plan = client_key()
    if limited(f"analyze:{key}", content.LIMITS.get(plan, 15)):
        raise ProviderError("Hourly limit reached.", 429)
    prompt = str(d.get("prompt") or "Describe this.")[:4000]
    images = [i for i in (d.get("images") or [])[:3] if isinstance(i, str) and i.startswith("data:image/")]
    text = str(d.get("text") or "")[:60000]
    if any(len(i) > 5_800_000 for i in images):
        raise ProviderError("Each image must be under 4 MB.", 400)
    registry = current_app.extensions["registry"]
    if images:
        slug = next((s.slug for s in registry.by_kind(Kind.VISION)), None)
        if not slug:
            raise ProviderError("No image model is available.", 503)
        payload = [{"type": "text", "text": prompt}] + [{"type": "image_url", "image_url": {"url": i}} for i in images]
        reply, spec = ai().complete(slug, payload, Kind.VISION, current_user())
    elif text:
        slug = d.get("model") if isinstance(d.get("model"), str) else "core"
        body = f"{prompt}\n\n--- File: {str(d.get('filename', ''))[:80]} ---\n{text}"
        reply, spec = ai().complete(slug, body, Kind.CHAT, current_user())
    else:
        raise ProviderError("Add a file first.", 400)
    return jsonify(reply=reply, model=spec.name)


@bp.post("/tts")
def tts():
    d = _json()
    text = str(d.get("text") or "").strip()
    if not text:
        raise ProviderError("Enter some text.", 400)
    if len(text) > 2000:
        raise ProviderError("Please keep it under 2,000 characters.", 400)
    key, _ = client_key()
    if limited(f"tts:{key}", content.HOURLY["tts"]):
        raise ProviderError(f"Voice limit reached ({content.HOURLY['tts']} per hour).", 429)
    audio = ai().speak(d.get("model", "voice"), text, str(d.get("voice", "")), current_user())
    return Response(audio, mimetype="audio/wav")


@bp.post("/stt")
def stt():
    f = request.files.get("file")
    if not f:
        raise ProviderError("Add an audio file.", 400)
    key, _ = client_key()
    if limited(f"stt:{key}", content.HOURLY["stt"]):
        raise ProviderError(f"Transcription limit reached ({content.HOURLY['stt']} per hour).", 429)
    text = ai().transcribe(request.form.get("model", "listen"), f, request.form.get("language", ""), current_user())
    return jsonify(text=text)


def _clean(d: dict, *fields: tuple[str, int]) -> list[str]:
    return [str(d.get(name) or "").strip()[:cap] for name, cap in fields]


@bp.post("/support")
def support():
    name, contact, message = _clean(_json(), ("name", 80), ("contact", 120), ("message", 1500))
    if not (name and contact and message):
        raise ProviderError("Name, contact and message are required.", 400)
    if limited(f"support:{request.remote_addr}", 5):
        raise ProviderError("Too many messages. Try again later.", 429)
    save_message("support", name, contact, message)
    notify(current_app.config["SUPPORT_WEBHOOK"], f"**Support** from **{name}** ({contact})\n{message}")
    return jsonify(ok=True)


@bp.post("/order")
def order():
    d = _json()
    name, contact, kind, budget, brief = _clean(d, ("name", 80), ("contact", 120), ("type", 40), ("budget", 40), ("brief", 1800))
    if not (name and contact and brief):
        raise ProviderError("Name, contact and a short brief are required.", 400)
    if limited(f"order:{request.remote_addr}", 3):
        raise ProviderError("Too many orders. Try again later.", 429)
    body = f"Type: {kind}\nBudget: {budget or 'not given'}\n{brief}"
    save_message("order", name, contact, body)
    notify(current_app.config["ORDER_WEBHOOK"], f"**New bot order** from **{name}** ({contact})\n{body}")
    return jsonify(ok=True)


@bp.post("/enquiry")
def enquiry():
    """Orders and quotes for the physical businesses (cards, photo booth, personalised gifts)."""
    d = _json()
    topic = str(d.get("topic") or "")
    if topic not in content.ENQUIRY_TOPICS:
        raise ProviderError("Choose what you are enquiring about.", 400)
    label, fields = content.ENQUIRY_TOPICS[topic]
    name, contact, details = _clean(d, ("name", 80), ("contact", 120), ("details", 1800))
    if not (name and contact):
        raise ProviderError("Your name and a way to reach you are required.", 400)
    if limited(f"enquiry:{request.remote_addr}", 4):
        raise ProviderError("Too many enquiries. Try again later.", 429)
    lines = [f"{title}: {val}" for key, title in fields if (val := str(d.get(key) or "").strip()[:200])]
    body = "\n".join([*lines, details or "(no extra details)"])
    save_message(topic, name, contact, body)
    notify(current_app.config["ORDER_WEBHOOK"], f"**New enquiry: {label}** from **{name}** ({contact})\n{body}")
    return jsonify(ok=True)


@bp.get("/status")
def status():
    health = ai().health()
    return jsonify(site=True, providers=health, orbitix=bool(health) and any(health.values()), configured=bool(health), checked=int(time.time()))
