"""Test fixtures: an app with a fake provider and an extra model, proving new models and providers plug in."""
import re
from collections.abc import Iterator

import pytest

from app import create_app
from app.ai.providers import PROVIDER_SPECS, Provider
from app.ai.registry import Access, Kind, ModelSpec


class FakeProvider(Provider):
    """Stands in for any provider. Echoes what it was asked so tests can check routing."""

    @property
    def configured(self) -> bool:
        return True

    def stream_chat(self, model_id, messages, system, params) -> Iterator[str]:
        yield f"[{model_id}] "
        yield messages[-1]["content"] if isinstance(messages[-1]["content"], str) else "image"
        self.last = {"system": system, "params": params, "messages": messages}

    def chat(self, model_id, messages, system, params) -> str:
        return f"[{model_id}] reply"

    def speak(self, model_id, text, voice) -> bytes:
        return b"RIFFfake"

    def transcribe(self, model_id, file, language="") -> str:
        return "fake transcript"


EXTRA = ModelSpec(
    slug="nova", name="Orbitix Nova", kind=Kind.CHAT, provider="custom", model_id="my-local-model",
    tagline="A model from a different provider.", icon="star",
    system="You are {name}. Answer in one word.", params={"temperature": 0.2},
)


@pytest.fixture()
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": tmp_path / "t.db", "SECRET_KEY": "test"}, extra_models=[EXTRA])
    spec = next(s for s in PROVIDER_SPECS if s.id == "custom")
    fake = FakeProvider(spec)
    app.extensions["registry"].providers["custom"] = fake
    for s in app.extensions["registry"].all():            # route every model through the fake provider
        app.extensions["registry"].providers[s.provider] = fake
    app.fake = fake
    return app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def csrf(client):
    """Returns headers carrying a valid CSRF token for the client's session."""
    html = client.get("/").get_data(as_text=True)
    token = re.search(r'name="csrf-token" content="([^"]+)"', html).group(1)
    return {"X-CSRF-Token": token}
