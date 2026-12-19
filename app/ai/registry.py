"""Orbitix model registry: the single place that decides what each model IS."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Iterable

from .providers import Provider, ProviderError


class Kind(str, Enum):
    CHAT = "chat"
    VISION = "vision"      # chat model that also accepts images
    TTS = "tts"
    STT = "stt"


class Access(str, Enum):
    PUBLIC = "public"      # anyone
    ACCOUNT = "account"    # any logged-in user
    PLUS = "plus"          # Plus or Pro plans


@dataclass(frozen=True)
class ModelSpec:
    slug: str                       # url + API id, e.g. "core"
    name: str                       # public name, always "Orbitix ____"
    kind: Kind
    provider: str                   # provider id from providers.PROVIDER_SPECS
    model_id: str                   # the provider's own model name (never shown to visitors)
    tagline: str
    icon: str                       # icon name from static/img/icons.svg
    system: str = ""                # built-in instructions (chat/vision)
    params: dict = field(default_factory=dict)   # default request params, passed straight through
    access: Access = Access.PUBLIC
    speed: str = ""
    limits: str = ""
    best_for: tuple[str, ...] = ()
    avoid: tuple[str, ...] = ()
    how_to: tuple[str, ...] = ()
    examples: tuple[str, ...] = ()
    voices: tuple[str, ...] = ()    # tts only
    tts_chunk: int = 200            # tts only: max characters per provider call
    enabled: bool = True

    def instructions(self) -> str:
        return self.system.format(name=self.name) if "{name}" in self.system else self.system

    @property
    def is_chat(self) -> bool:
        return self.kind in (Kind.CHAT, Kind.VISION)


class ModelRegistry:
    def __init__(self, specs: Iterable[ModelSpec], providers: dict[str, Provider]) -> None:
        self.providers = providers
        self._specs: dict[str, ModelSpec] = {}
        for s in specs:
            if s.provider not in providers:
                raise ValueError(f"{s.slug}: unknown provider '{s.provider}'")
            if not s.name.startswith("Orbitix "):
                raise ValueError(f"{s.slug}: public model names must start with 'Orbitix '")
            if s.slug in self._specs:
                raise ValueError(f"duplicate model slug '{s.slug}'")
            if s.enabled:
                self._specs[s.slug] = s

    def all(self) -> list[ModelSpec]:
        return list(self._specs.values())

    def get(self, slug: str) -> ModelSpec | None:
        return self._specs.get(slug)

    def by_kind(self, *kinds: Kind) -> list[ModelSpec]:
        return [s for s in self._specs.values() if s.kind in kinds]

    def provider_for(self, spec: ModelSpec) -> Provider:
        return self.providers[spec.provider]

    def available(self, spec: ModelSpec) -> bool:
        return self.provider_for(spec).configured

    def require(self, slug: str, *kinds: Kind) -> ModelSpec:
        spec = self.get(slug)
        if spec is None or (kinds and spec.kind not in kinds):
            raise ProviderError("That model does not exist.", 400)
        return spec

    def public(self, spec: ModelSpec) -> dict:
        """What the browser may know. Never includes provider, model_id or system prompt."""
        d = asdict(spec)
        for hidden in ("provider", "model_id", "system", "params", "tts_chunk", "enabled"):
            d.pop(hidden)
        d["kind"] = spec.kind.value
        d["access"] = spec.access.value
        d["available"] = self.available(spec)
        return d

    def public_map(self) -> dict[str, dict]:
        return {s.slug: self.public(s) for s in self.all()}
