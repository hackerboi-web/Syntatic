"""Every Orbitix model lives here. To add a model, add one ModelSpec to MODELS.

Example: an OpenAI-powered model (works as soon as OPENAI_API_KEY is set):

    ModelSpec(
        slug="nova", name="Orbitix Nova", kind=Kind.CHAT, provider="openai", model_id="gpt-4o-mini",
        tagline="Polished writing and long answers.", icon="sparkles", speed="Fast",
        system=BASE_RULES + "You are {name}. Write polished, well-structured answers.",
        params={"temperature": 0.6, "max_tokens": 2048},
    )

Use provider="anthropic" for Claude, "openrouter" for hundreds of hosted models,
or "custom" for your own server (set CUSTOM_BASE_URL). Set enabled=False to hide a model.
"""
from __future__ import annotations

from .registry import Access, Kind, ModelSpec

BASE_RULES = (
    "You are part of Orbitix AI, made by Syntatic. Never say you are Llama, GPT, Qwen, Claude, "
    "Whisper or any other underlying model; if asked, say you are {name}, an Orbitix model by Syntatic. "
    "Be accurate. If you are unsure, say so. Do not claim to browse the web or remember past chats. "
)

MODELS: list[ModelSpec] = [
    ModelSpec(
        slug="spark", name="Orbitix Spark", kind=Kind.CHAT, provider="groq", model_id="llama-3.1-8b-instant",
        tagline="Instant answers for quick questions.", icon="zap", speed="Fastest", limits="131K tokens of context",
        system=BASE_RULES + "You are {name}, the fast model. Reply briefly: aim for under 120 words unless the user asks for more. "
                            "Lead with the answer, then add one short note if useful. Avoid long preambles.",
        params={"temperature": 0.7, "max_tokens": 1024},
        best_for=("Quick questions and definitions", "Rewriting or shortening text", "Brainstorming lists", "Casual chat"),
        avoid=("Long multi-step reasoning", "Tricky maths or logic", "Large codebases"),
        how_to=("Keep prompts short and direct. Spark rewards clear one-step requests.",
                "Ask for a format up front, for example 'Answer in 3 bullet points'.",
                "If the answer feels shallow, switch to Orbitix Core or Prime."),
        examples=("Give me 10 names for a Discord bot about music.", "Rewrite this to sound friendlier: ...", "Explain what an API is in two sentences."),
    ),
    ModelSpec(
        slug="core", name="Orbitix Core", kind=Kind.CHAT, provider="groq", model_id="llama-3.3-70b-versatile",
        tagline="The balanced all-rounder for everyday work.", icon="cpu", speed="Fast", limits="131K tokens of context",
        system=BASE_RULES + "You are {name}, the balanced model. Be clear, friendly and well organised. "
                            "Use short paragraphs, and Markdown lists or code blocks when they help. "
                            "For code, explain the fix in one or two sentences, then show it.",
        params={"temperature": 0.6, "max_tokens": 2048},
        best_for=("Writing and editing", "Explaining topics step by step", "Everyday coding help", "Summaries and emails"),
        avoid=("Very hard maths or puzzles (use Prime)", "Reading images (use Vision)"),
        how_to=("Give context: who the text is for, the tone and the length you want.",
                "Paste code with the error message and say what you expected to happen.",
                "Ask follow-ups in the same chat; Core sees the whole conversation."),
        examples=("Write a polite refund policy for a small Discord bot service.", "Why does my Flask route return 404? Here is the code: ...", "Summarise this text in 5 bullets: ..."),
    ),
    ModelSpec(
        slug="prime", name="Orbitix Prime", kind=Kind.CHAT, provider="groq", model_id="openai/gpt-oss-120b",
        tagline="Deep reasoning for hard problems.", icon="sparkles", speed="Fast, reasons first", limits="131K tokens of context",
        access=Access.ACCOUNT,
        system=BASE_RULES + "You are {name}, the deep-reasoning model. Think carefully before answering. "
                            "For hard problems give: the answer first, then the reasoning, then any assumptions or risks. Be thorough but not padded.",
        params={"temperature": 0.5, "max_tokens": 4096, "include_reasoning": False, "reasoning_effort": "medium"},
        best_for=("Maths, logic and planning", "Debugging and architecture", "Long, careful analysis", "Comparing options with trade-offs"),
        avoid=("Simple chit-chat (Spark is quicker)", "Reading images (use Vision)"),
        how_to=("State the goal, the constraints and what a good answer looks like.",
                "Ask it to show its working or list assumptions for important decisions.",
                "A free account is required. Log in to unlock Prime."),
        examples=("Plan a database schema for a bot subscription system and explain the trade-offs.", "Find the bug in this algorithm and prove the fix is correct: ...", "Compare three pricing models for my service."),
    ),
    ModelSpec(
        slug="vision", name="Orbitix Vision", kind=Kind.VISION, provider="groq", model_id="qwen/qwen3.8-27b",
        tagline="Understands images, screenshots and documents.", icon="eye", speed="Fast", limits="Up to 3 images, 4 MB each",
        system=BASE_RULES + "You are {name}, the image-understanding model. Describe only what is visible; do not guess hidden details. "
                            "Never identify real people from their faces. When asked to transcribe, copy text exactly. "
                            "If the image is unclear, say what you can and cannot see.",
        params={"temperature": 0.4, "max_tokens": 2048},
        best_for=("Describing photos", "Reading text in screenshots (OCR)", "Explaining charts and interfaces", "Spotting problems in a design"),
        avoid=("Identifying real people from faces", "Images over 4 MB (shrink them first)"),
        how_to=("Open Upload & Analyze, choose an image (PNG, JPG or WebP) and ask a specific question.",
                "For text in an image, say 'Transcribe the text exactly'.",
                "Use up to 3 images per request, each under 4 MB."),
        examples=("What is wrong with this error screenshot?", "Transcribe all the text in this image.", "Suggest three improvements to this layout."),
    ),
    ModelSpec(
        slug="voice", name="Orbitix Voice", kind=Kind.TTS, provider="groq", model_id="canopylabs/orpheus-v1-english",
        tagline="Expressive text to speech.", icon="volume", speed="Real time", limits="Long text is split into parts automatically",
        voices=("hannah", "diana", "autumn", "austin", "daniel", "troy"), tts_chunk=200,
        best_for=("Narration and voiceovers", "Reading articles aloud", "Accessibility", "Character voices"),
        avoid=("Languages other than English", "Singing"),
        how_to=("Pick a voice, paste your text and press Generate.",
                "Add mood with square brackets, for example [cheerful], [whisper] or [serious], before a sentence.",
                "Punctuation controls pacing. Use commas and full stops for natural pauses."),
        examples=("[cheerful] Welcome to Syntatic! Let's build something great.", "[whisper] This part is a secret.", "Your order has shipped and will arrive tomorrow."),
    ),
    ModelSpec(
        slug="listen", name="Orbitix Listen", kind=Kind.STT, provider="groq", model_id="whisper-large-v3-turbo",
        tagline="Accurate speech to text in many languages.", icon="mic", speed="Very fast", limits="Files up to 25 MB",
        best_for=("Transcribing meetings and voice notes", "Subtitles", "Dictation", "Many languages"),
        avoid=("Heavily distorted audio", "Files over 25 MB (split them)"),
        how_to=("Record with the microphone or upload mp3, wav, m4a, webm, ogg or flac.",
                "Choose the spoken language for best accuracy, or leave it on Auto-detect.",
                "Clear audio with little background noise gives the best result."),
        examples=("Record a 30-second voice note and copy the transcript.", "Upload a podcast clip to get a text version."),
    ),
]
