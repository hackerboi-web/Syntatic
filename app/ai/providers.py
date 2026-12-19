"""Provider adapters. A provider knows HOW to talk to a company's API.

Add a provider by (1) adding a ProviderSpec to PROVIDER_SPECS and (2) setting its
API key in the environment. Anything that speaks the OpenAI wire format
(OpenAI, Groq, OpenRouter, Mistral, Together, DeepSeek, Ollama, LM Studio, vLLM...)
needs no new code. Providers with their own format get a subclass (see Anthropic).
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import wave
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Iterator

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class ProviderError(Exception):
    """Raised with a message that is safe to show to visitors."""

    def __init__(self, message: str, status: int = 502) -> None:
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class ProviderSpec:
    id: str
    name: str
    base_url: str
    env_key: str                      # environment variable holding the API key
    protocol: str = "openai"          # "openai" or "anthropic"
    needs_key: bool = True
    base_url_env: str = ""            # optional env var overriding base_url
    headers: dict[str, str] = field(default_factory=dict)


PROVIDER_SPECS: list[ProviderSpec] = [
    ProviderSpec("groq", "Groq", "https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    ProviderSpec("openai", "OpenAI", "https://api.openai.com/v1", "OPENAI_API_KEY"),
    ProviderSpec("anthropic", "Anthropic", "https://api.anthropic.com/v1", "ANTHROPIC_API_KEY", protocol="anthropic"),
    ProviderSpec("openrouter", "OpenRouter", "https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    ProviderSpec("mistral", "Mistral", "https://api.mistral.ai/v1", "MISTRAL_API_KEY"),
    ProviderSpec("together", "Together", "https://api.together.xyz/v1", "TOGETHER_API_KEY"),
    ProviderSpec("deepseek", "DeepSeek", "https://api.deepseek.com/v1", "DEEPSEEK_API_KEY"),
    ProviderSpec("custom", "Custom server", "http://localhost:11434/v1", "CUSTOM_API_KEY",
                 needs_key=False, base_url_env="CUSTOM_BASE_URL"),
]


def _session() -> requests.Session:
    s = requests.Session()
    retry = Retry(total=2, backoff_factor=0.4, status_forcelist=(502, 503, 504), allowed_methods=frozenset({"POST", "GET"}))
    s.mount("https://", HTTPAdapter(max_retries=retry, pool_maxsize=20))
    s.mount("http://", HTTPAdapter(max_retries=retry))
    return s


class Provider(ABC):
    """Interface every provider implements. Unsupported features raise ProviderError."""

    def __init__(self, spec: ProviderSpec) -> None:
        self.spec = spec
        self.http = _session()

    # --- configuration ---
    @property
    def base_url(self) -> str:
        return (os.environ.get(self.spec.base_url_env) if self.spec.base_url_env else None) or self.spec.base_url

    @property
    def api_key(self) -> str:
        return os.environ.get(self.spec.env_key, "")

    @property
    def configured(self) -> bool:
        if self.spec.needs_key:
            return bool(self.api_key)
        return bool(self.api_key or (self.spec.base_url_env and os.environ.get(self.spec.base_url_env)))

    def _require(self) -> None:
        if not self.configured:
            raise ProviderError("This model is not configured on the server yet.", 503)

    # --- capabilities ---
    @abstractmethod
    def stream_chat(self, model_id: str, messages: list[dict], system: str, params: dict) -> Iterator[str]: ...

    @abstractmethod
    def chat(self, model_id: str, messages: list[dict], system: str, params: dict) -> str: ...

    def speak(self, model_id: str, text: str, voice: str) -> bytes:
        raise ProviderError(f"{self.spec.name} text to speech is not supported here.", 400)

    def transcribe(self, model_id: str, file, language: str = "") -> str:
        raise ProviderError(f"{self.spec.name} speech to text is not supported here.", 400)

    def ping(self) -> bool:
        return self.configured


def _error_from(resp: requests.Response) -> ProviderError:
    try:
        body = resp.json()
        msg = (body.get("error") or {}).get("message") or body.get("message") or resp.text
    except ValueError:
        msg = resp.text
    if resp.status_code == 429:
        return ProviderError("Orbitix is busy right now. Try again in a few seconds.", 429)
    if resp.status_code in (401, 403):
        return ProviderError("The AI provider rejected the server's key. The site owner needs to check it.", 502)
    return ProviderError((msg or "The AI provider returned an error.")[:300], 502 if resp.status_code >= 500 else 400)


class OpenAICompatible(Provider):
    def _headers(self) -> dict[str, str]:
        h = dict(self.spec.headers)
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def _body(self, model_id, messages, system, params, stream) -> dict:
        p = dict(params)
        max_tokens = p.pop("max_tokens", 1024)
        return {"model": model_id, "messages": [{"role": "system", "content": system}, *messages],
                "max_completion_tokens": max_tokens, "stream": stream, **p}

    def _post(self, path: str, **kw) -> requests.Response:
        self._require()
        try:
            return self.http.post(f"{self.base_url}{path}", headers=self._headers(), timeout=kw.pop("timeout", 60), **kw)
        except requests.RequestException as exc:
            raise ProviderError("Could not reach the AI provider. Try again shortly.", 502) from exc

    def stream_chat(self, model_id, messages, system, params):
        r = self._post("/chat/completions", json=self._body(model_id, messages, system, params, True), stream=True)
        if r.status_code != 200:
            raise _error_from(r)
        for line in r.iter_lines():
            if not line.startswith(b"data: "):
                continue
            data = line[6:]
            if data == b"[DONE]":
                break
            try:
                piece = json.loads(data)["choices"][0]["delta"].get("content")
            except (ValueError, KeyError, IndexError):
                continue
            if piece:
                yield piece

    def chat(self, model_id, messages, system, params):
        r = self._post("/chat/completions", json=self._body(model_id, messages, system, params, False), timeout=90)
        if r.status_code != 200:
            raise _error_from(r)
        text = r.json()["choices"][0]["message"].get("content") or ""
        return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()

    def speak(self, model_id, text, voice):
        r = self._post("/audio/speech", json={"model": model_id, "input": text, "voice": voice, "response_format": "wav"})
        if r.status_code != 200:
            raise _error_from(r)
        return r.content

    def transcribe(self, model_id, file, language=""):
        data = {"model": model_id, "response_format": "json", **({"language": language} if language else {})}
        r = self._post("/audio/transcriptions", data=data, timeout=120,
                       files={"file": (file.filename or "audio.webm", file.stream, file.mimetype or "audio/webm")})
        if r.status_code != 200:
            raise _error_from(r)
        return r.json().get("text", "").strip()

    def ping(self) -> bool:
        if not self.configured:
            return False
        try:
            return self.http.get(f"{self.base_url}/models", headers=self._headers(), timeout=6).status_code == 200
        except requests.RequestException:
            return False


class Anthropic(Provider):
    VERSION = "2023-06-01"

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self.api_key, "anthropic-version": self.VERSION}

    @staticmethod
    def _convert(messages: list[dict]) -> list[dict]:
        out = []
        for m in messages:
            c = m["content"]
            if isinstance(c, list):
                parts = []
                for p in c:
                    if p.get("type") == "image_url":
                        mt = re.match(r"data:(image/[\w.+-]+);base64,(.*)", p["image_url"]["url"], re.S)
                        if mt:
                            parts.append({"type": "image", "source": {"type": "base64", "media_type": mt.group(1), "data": mt.group(2)}})
                    else:
                        parts.append({"type": "text", "text": p.get("text", "")})
                c = parts
            out.append({"role": m["role"], "content": c})
        return out

    def _body(self, model_id, messages, system, params, stream):
        p = dict(params)
        return {"model": model_id, "system": system, "messages": self._convert(messages),
                "max_tokens": p.pop("max_tokens", 1024), "stream": stream, **p}

    def _post(self, **kw):
        self._require()
        try:
            return self.http.post(f"{self.base_url}/messages", headers=self._headers(), timeout=kw.pop("timeout", 60), **kw)
        except requests.RequestException as exc:
            raise ProviderError("Could not reach the AI provider. Try again shortly.", 502) from exc

    def stream_chat(self, model_id, messages, system, params):
        r = self._post(json=self._body(model_id, messages, system, params, True), stream=True)
        if r.status_code != 200:
            raise _error_from(r)
        for line in r.iter_lines():
            if not line.startswith(b"data: "):
                continue
            try:
                ev = json.loads(line[6:])
            except ValueError:
                continue
            if ev.get("type") == "content_block_delta" and ev["delta"].get("type") == "text_delta":
                yield ev["delta"]["text"]

    def chat(self, model_id, messages, system, params):
        r = self._post(json=self._body(model_id, messages, system, params, False), timeout=90)
        if r.status_code != 200:
            raise _error_from(r)
        return "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text").strip()


PROTOCOLS = {"openai": OpenAICompatible, "anthropic": Anthropic}


def build_providers() -> dict[str, Provider]:
    return {s.id: PROTOCOLS[s.protocol](s) for s in PROVIDER_SPECS}


# ---------- audio helpers ----------
def split_text(text: str, limit: int) -> list[str]:
    """Split on sentences into chunks of at most `limit` characters."""
    parts: list[str] = []
    cur = ""
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        while len(sentence) > limit:
            cut = sentence.rfind(" ", 0, limit)
            cut = cut if cut > limit // 4 else limit
            if cur:
                parts.append(cur)
                cur = ""
            parts.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if len(cur) + len(sentence) + 1 <= limit:
            cur = f"{cur} {sentence}".strip()
        else:
            if cur:
                parts.append(cur)
            cur = sentence
    if cur:
        parts.append(cur)
    return [p for p in parts if p]


def join_wavs(blobs: list[bytes]) -> bytes:
    if len(blobs) == 1:
        return blobs[0]
    frames, params = [], None
    for blob in blobs:
        with wave.open(io.BytesIO(blob)) as w:
            params = params or w.getparams()
            frames.append(w.readframes(w.getnframes()))
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setparams(params)
        for f in frames:
            w.writeframes(f)
    return out.getvalue()
