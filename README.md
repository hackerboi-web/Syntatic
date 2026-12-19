# Syntatic

Flask + plain HTML, CSS and ES modules. No build step. Orbitix AI models run through a small provider layer, so models from Groq, OpenAI, Anthropic, OpenRouter, Mistral, Together, DeepSeek or any OpenAI-compatible server can sit side by side.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # then fill in SECRET_KEY and GROQ_API_KEY
flask --app wsgi run --debug                           # http://127.0.0.1:5000
```

A model only shows as available when its provider has a key. With no keys the site still runs and Orbitix says it is not configured.

## Add a model

Open `app/ai/catalog.py` and add one `ModelSpec` to `MODELS`. The name must start with `Orbitix `.

```python
ModelSpec(
    slug="nova", name="Orbitix Nova", kind=Kind.CHAT,
    provider="openai", model_id="gpt-4o-mini",            # provider id + the provider's own model name
    tagline="Great at structured answers.", icon="star",
    system=BASE_RULES + "You are {name}. Always reply with a short summary first.",
    params={"temperature": 0.5, "max_tokens": 1500},
    best_for=("Reports",), avoid=("Poetry",), how_to=("Ask for a format.",), examples=("Summarise this: ...",),
)
```

Then set `OPENAI_API_KEY` in `.env`. The model appears in Chat, Advanced, the Models page, its own guide page, the home page and the API. Its instructions are shown on its guide page. Kinds: `CHAT`, `VISION`, `TTS`, `STT`.

## Add a provider

Anything that speaks the OpenAI wire format needs one line in `PROVIDER_SPECS` (`app/ai/providers.py`):

```python
ProviderSpec("perplexity", "Perplexity", "https://api.perplexity.ai", "PERPLEXITY_API_KEY"),
```

For a local server (Ollama, LM Studio, vLLM) use the built-in `custom` provider: set `CUSTOM_BASE_URL=http://localhost:11434/v1` and use `provider="custom"`. A provider with a different protocol subclasses `Provider` and is registered in `PROTOCOLS` (Anthropic is the worked example).

## Accounts and plans

```bash
flask --app wsgi set-plan you@example.com pro     # free | plus | pro
flask --app wsgi messages --kind order            # read stored orders and support messages
```

Plans change chat limits (`LIMITS` in `app/content.py`). Orbitix Prime is open to any logged-in account. Change `access=` on a model to `Access.PLUS` to restrict it.

## Cards, photo booth and personalised gifts

These three are real businesses, not online tools. Their wording, options and prices live in `app/content.py` (`CARDS`, `BOOTH`, `CREATIONS`). Every price is `None` until confirmed, which shows "Price on request". Set it to a string such as `"£45"` and it appears on the site. `PAYMENT_NOTE` is the payment sentence shown on each page. There is no online checkout: visitors send an enquiry.

Enquiries are saved and, if `ORDER_WEBHOOK` is set, posted to Discord. Read them with `flask --app wsgi messages --kind booth` (or `cards`, `creations`). `CONTENT_TO_CONFIRM.md` is a checklist to send to Mum and Dad.

## Shems Bar (home bar)

A private page at `/shems/bar`. It is not linked anywhere and search engines are told to ignore it, so people need the address.

- **Admin:** `/shems/bar/admin` (change it with `BAR_ADMIN_PATH`). It has no link or button. Set `BAR_ADMIN_PASSWORD` in `.env` to enable it, and leave it empty to switch the admin off completely. There you flip the bar open or closed, watch orders arrive, mark them preparing, served, paid or cancelled, and edit the menu and stock.
- **Closed:** the bar starts closed. While closed, every control is disabled, orders are refused by the server, and a grey translucent box covers the page content but not the sidebar or topbar.
- **Stock:** an item with an empty stock is unlimited. Orders take stock off the shelf, and cancelling an order puts it back. Items show "Only N left" at 5 or fewer and "Out of stock" at 0.
- **Recommendations:** items marked "Always recommend" always show. The rest of the picks rotate every `BAR_ROTATE_MINUTES` (default 180), skipping anything out of stock.
- **Payment:** guests choose from `BAR_PAY_METHODS` and are shown `BAR_PAY_NOTE`. You tick Paid in the admin when you have been paid. There is no card processing. A card provider such as Stripe would need its own account and keys.
- **Sample menu:** an empty bar is filled once with example drinks and prices. Edit or delete them in the admin.
- Each new order can post to Discord with `BAR_WEBHOOK` (falls back to `ORDER_WEBHOOK`).

## Edit content

`app/content.py` holds navigation, page titles, plans, limits, FAQ, Roblox snippets and bot types. Page markup is in `app/templates/pages/`. Design tokens (colours, type, spacing, motion) are in `app/static/css/tokens.css`.

## Deploy

```bash
gunicorn wsgi:app --workers 2 --threads 8 --timeout 120
```

Put it behind HTTPS (Nginx, Caddy or your host). Set `SECURE_COOKIES=1`, a long random `SECRET_KEY` and `SITE_URL`. For streaming replies through Nginx keep `proxy_buffering off` (the app already sends `X-Accel-Buffering: no`). Rate limits are held in memory per process; with more than one worker, swap `MemoryLimiter` in `app/security.py` for Redis.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests use a fake provider plus an extra model from a different provider, so they prove new models plug in without touching Groq.

## Structure

```
app/ai/        providers, registry, catalog (add models here), service
app/web/       pages, auth, api blueprints
app/static/    css (tokens, base, shell, pages), js (core modules, pages), fonts, icons sprite
app/templates/ base, partials, pages
tools/         build_icons.py rebuilds the icon sprite from Lucide
tests/         pytest suite
```
Testing from a phone over plain http on your LAN: set `SECURE_COOKIES=0` in `.env`, otherwise the login cookie is not stored.
