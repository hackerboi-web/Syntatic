import pytest

from app.ai.registry import ModelRegistry, ModelSpec, Kind


def test_every_public_name_starts_with_orbitix(app):
    assert all(s.name.startswith("Orbitix ") for s in app.extensions["registry"].all())


def test_name_rule_enforced(app):
    bad = ModelSpec(slug="x", name="Other Name", kind=Kind.CHAT, provider="custom", model_id="m", tagline="", icon="bot")
    with pytest.raises(ValueError):
        ModelRegistry([bad], app.extensions["registry"].providers)


def test_extra_model_from_another_provider_appears_everywhere(client):
    models = client.get("/api/models").json["models"]
    assert models["nova"]["name"] == "Orbitix Nova"
    assert "model_id" not in models["nova"] and "provider" not in models["nova"]
    assert b"Orbitix Nova" in client.get("/orbitix/models").data
    assert client.get("/orbitix/models/nova").status_code == 200


def test_each_model_has_its_own_instructions(app):
    systems = {s.slug: s.instructions() for s in app.extensions["registry"].all() if s.is_chat}
    assert len(set(systems.values())) == len(systems)
    assert "Orbitix Nova" in systems["nova"]


def test_chat_uses_model_instructions_and_provider(app, client, csrf):
    r = client.post("/api/chat", json={"model": "nova", "messages": [{"role": "user", "content": "hi"}]}, headers=csrf)
    assert r.get_data(as_text=True) == "[my-local-model] hi"
    assert "Answer in one word" in app.fake.last["system"]
    assert app.fake.last["params"]["temperature"] == 0.2


def test_user_extra_instructions_are_appended(app, client, csrf):
    client.post("/api/chat", json={"model": "core", "system": "Talk like a pirate", "messages": [{"role": "user", "content": "hi"}]}, headers=csrf).get_data()
    assert "Talk like a pirate" in app.fake.last["system"] and "Orbitix Core" in app.fake.last["system"]


def test_params_are_clamped(app, client, csrf):
    client.post("/api/chat", json={"model": "core", "options": {"temperature": 99, "max_tokens": 10**9}, "messages": [{"role": "user", "content": "hi"}]}, headers=csrf).get_data()
    assert app.fake.last["params"]["temperature"] <= 1.5 and app.fake.last["params"]["max_tokens"] <= 8192


def test_account_model_requires_login(client, csrf):
    r = client.post("/api/chat", json={"model": "prime", "messages": [{"role": "user", "content": "hi"}]}, headers=csrf)
    assert r.status_code in (401, 403)


def test_unknown_model_rejected(client, csrf):
    assert client.post("/api/chat", json={"model": "nope", "messages": [{"role": "user", "content": "hi"}]}, headers=csrf).status_code == 400


def test_tts_and_stt(client, csrf):
    r = client.post("/api/tts", json={"text": "Hello", "model": "voice", "voice": "hannah"}, headers=csrf)
    assert r.status_code == 200 and r.mimetype == "audio/wav"
    import io
    r = client.post("/api/stt", data={"file": (io.BytesIO(b"x"), "a.wav"), "model": "listen"}, headers=csrf)
    assert r.json["text"] == "fake transcript"
