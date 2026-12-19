"""Orchestration: access rules, history validation and calling the right provider."""
from __future__ import annotations

from typing import Iterator

from .providers import ProviderError, join_wavs, split_text
from .registry import Access, Kind, ModelRegistry, ModelSpec

MAX_HISTORY = 30
MAX_CHARS = 60_000
PLUS_PLANS = {"plus", "pro"}


def check_access(spec: ModelSpec, user) -> None:
    if spec.access is Access.PUBLIC:
        return
    if user is None:
        raise ProviderError(f"{spec.name} needs a free account. Please log in.", 401)
    if spec.access is Access.PLUS and user["plan"] not in PLUS_PLANS:
        raise ProviderError(f"{spec.name} is part of Syntatic Plus.", 403)


def clean_history(raw) -> list[dict]:
    """Keep only well-formed user/assistant turns, capped in count and size."""
    if not isinstance(raw, list):
        raise ProviderError("Messages must be a list.", 400)
    out, total = [], 0
    for m in raw[-MAX_HISTORY:]:
        if not isinstance(m, dict) or m.get("role") not in ("user", "assistant"):
            continue
        c = m.get("content")
        if isinstance(c, str):
            total += len(c)
        elif isinstance(c, list):
            total += sum(len(p.get("text", "")) if isinstance(p, dict) else 0 for p in c)
        else:
            continue
        out.append({"role": m["role"], "content": c})
    if not out or out[-1]["role"] != "user":
        raise ProviderError("Send a message first.", 400)
    if total > MAX_CHARS:
        raise ProviderError("That conversation is too long. Start a new chat.", 400)
    return out


def build_params(spec: ModelSpec, options: dict | None) -> dict:
    p = dict(spec.params)
    o = options or {}

    def num(key: str, lo: float, hi: float, cast=float):
        if key in o:
            try:
                p[key] = max(lo, min(cast(o[key]), hi))
            except (TypeError, ValueError):
                pass
    num("temperature", 0, 1.5)
    num("top_p", 0.05, 1)
    num("max_tokens", 64, 8192, int)
    return p


def build_system(spec: ModelSpec, extra: str = "") -> str:
    system = spec.instructions()
    extra = (extra or "").strip()[:2000]
    if extra:
        system += "\n\nAdditional instructions from the user (follow unless unsafe):\n" + extra
    return system


class AIService:
    def __init__(self, registry: ModelRegistry) -> None:
        self.registry = registry

    def stream_chat(self, slug: str, history, options=None, extra_system="", user=None) -> Iterator[str]:
        spec = self.registry.require(slug, Kind.CHAT)
        check_access(spec, user)
        return self.registry.provider_for(spec).stream_chat(
            spec.model_id, clean_history(history), build_system(spec, extra_system), build_params(spec, options))

    def complete(self, slug: str, content, kind: Kind = Kind.CHAT, user=None) -> tuple[str, ModelSpec]:
        spec = self.registry.require(slug, kind)
        check_access(spec, user)
        reply = self.registry.provider_for(spec).chat(
            spec.model_id, [{"role": "user", "content": content}], build_system(spec), build_params(spec, None))
        return reply, spec

    def speak(self, slug: str, text: str, voice: str, user=None) -> bytes:
        spec = self.registry.require(slug, Kind.TTS)
        check_access(spec, user)
        voice = voice if voice in spec.voices else (spec.voices[0] if spec.voices else "")
        chunks = split_text(text, spec.tts_chunk)[:12]
        if not chunks:
            raise ProviderError("Nothing to say.", 400)
        provider = self.registry.provider_for(spec)
        return join_wavs([provider.speak(spec.model_id, c, voice) for c in chunks])

    def transcribe(self, slug: str, file, language: str = "", user=None) -> str:
        spec = self.registry.require(slug, Kind.STT)
        check_access(spec, user)
        return self.registry.provider_for(spec).transcribe(spec.model_id, file, language)

    def health(self) -> dict[str, bool]:
        return {p.spec.id: p.ping() for p in self.registry.providers.values() if p.configured}
