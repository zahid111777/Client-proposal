"""AI services — multi-provider LLM with automatic fallback and OpenAI transcription."""

import json
import logging

import google.generativeai as genai
import httpx
import openai
from groq import Groq

from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

# ---------- OpenAI client (used for Whisper transcription + LLM fallback) ----------
openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY, timeout=120)

# ---------- Gemini setup ----------
if settings.GEMINI_API_KEY:
    genai.configure(api_key=settings.GEMINI_API_KEY)

# ---------- Groq client ----------
groq_client = Groq(api_key=settings.GROQ_API_KEY) if settings.GROQ_API_KEY else None

# ---------- OpenRouter constants ----------
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

PROPOSAL_SYSTEM_PROMPT = """You are an expert software consultant. Based on the following meeting transcript, generate a professional project proposal.

Include these sections:
- Project Title (as a top-level # heading)
- Overview
- Objectives
- Scope of Work
- Features
- Timeline with Milestones
- Deliverables
- Estimated Cost
- Assumptions
- Terms & Conditions

FORMATTING RULES — follow these exactly:
1. Every section heading must be on its own line (e.g. "## Objectives").
2. Every bullet point must be on its own separate line starting with "- ".
3. Never put list items on the same line as a heading.
4. Use blank lines between headings and their list items.
5. Use **bold** for emphasis inside list items, not as bullet replacements.
6. Format tables with proper Markdown pipe syntax.
7. Do NOT compress multiple items onto one line.

Example of CORRECT formatting:
## Objectives

- First objective here.
- Second objective here.
- Third objective here.

## Timeline with Milestones

- **Week 1-2:** Discovery and planning.
- **Week 3-4:** Design phase.
"""

JSON_SYSTEM_PROMPT = (
    "You are an expert software consultant. Convert the following project proposal "
    "into a JSON object with keys: title, overview, objectives (array), scope_of_work, "
    "features (array of objects with name and description), timeline (array of objects "
    "with milestone and date), deliverables (array), estimated_cost, assumptions (array), "
    "terms_and_conditions. Return ONLY valid JSON, no markdown fences."
)


# ─────────────────── Provider call functions ───────────────────


def _call_gemini(system_prompt: str, user_prompt: str, temperature: float) -> str:
    """Call Google Gemini API."""
    model = genai.GenerativeModel(
        model_name=settings.GEMINI_MODEL,
        system_instruction=system_prompt,
    )
    response = model.generate_content(
        user_prompt,
        generation_config=genai.types.GenerationConfig(temperature=temperature),
    )
    return response.text


def _call_groq(system_prompt: str, user_prompt: str, temperature: float) -> str:
    """Call Groq API."""
    response = groq_client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
    )
    return response.choices[0].message.content


def _call_openrouter(system_prompt: str, user_prompt: str, temperature: float) -> str:
    """Call OpenRouter API (OpenAI-compatible)."""
    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.OPENROUTER_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
    }
    with httpx.Client(timeout=120) as http:
        resp = http.post(f"{OPENROUTER_BASE_URL}/chat/completions", json=payload, headers=headers)
        resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def _call_openai(system_prompt: str, user_prompt: str, temperature: float) -> str:
    """Call OpenAI API."""
    response = openai_client.chat.completions.create(
        model=settings.OPENAI_LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
    )
    return response.choices[0].message.content


# ─────────────────── Fallback orchestrator ───────────────────


def _build_provider_chain():
    """Build an ordered list of (name, call_fn) tuples for available providers."""
    providers = []
    if settings.GEMINI_API_KEY:
        providers.append(("Gemini", _call_gemini))
    if settings.GROQ_API_KEY and groq_client:
        providers.append(("Groq", _call_groq))
    if settings.OPENROUTER_API_KEY:
        providers.append(("OpenRouter", _call_openrouter))
    if settings.OPENAI_API_KEY:
        providers.append(("OpenAI", _call_openai))
    return providers


def _call_llm_with_fallback(system_prompt: str, user_prompt: str, temperature: float) -> str:
    """Try each LLM provider in order; return the first successful response."""
    providers = _build_provider_chain()
    if not providers:
        raise RuntimeError("No LLM API keys configured. Set at least one of: GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY, OPENAI_API_KEY.")

    last_exc = None
    for name, call_fn in providers:
        try:
            logger.info("Trying LLM provider: %s", name)
            result = call_fn(system_prompt, user_prompt, temperature)
            logger.info("LLM provider %s succeeded", name)
            return result
        except Exception as exc:
            logger.warning("LLM provider %s failed: %s", name, exc)
            last_exc = exc

    raise RuntimeError(f"All LLM providers failed. Last error: {last_exc}") from last_exc


# ─────────────────── Public API ───────────────────


def transcribe_audio(file_path: str) -> dict:
    """Transcribe an audio/video file using OpenAI Whisper.

    Returns dict with keys: text, language, duration.
    """
    with open(file_path, "rb") as audio_file:
        response = openai_client.audio.transcriptions.create(
            model=settings.OPENAI_TRANSCRIPTION_MODEL,
            file=audio_file,
            response_format="verbose_json",
        )
    return {
        "text": response.text,
        "language": getattr(response, "language", None),
        "duration": getattr(response, "duration", None),
    }


def generate_proposal(transcript: str) -> dict:
    """Send transcript to LLM and receive a structured proposal.

    Uses fallback chain: Gemini -> Groq -> OpenRouter -> OpenAI.
    Returns dict with keys: title, content_markdown, content_json.
    """
    # Step 1: Generate the markdown proposal
    content_md = _call_llm_with_fallback(
        PROPOSAL_SYSTEM_PROMPT,
        f"Transcript:\n\n{transcript}",
        temperature=0.4,
    )

    # Extract title from first markdown heading
    title = "Project Proposal"
    for line in content_md.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            title = stripped.lstrip("# ").strip()
            break

    # Step 2: Convert markdown to structured JSON
    try:
        json_text = _call_llm_with_fallback(
            JSON_SYSTEM_PROMPT,
            content_md,
            temperature=0.1,
        )
        # Strip markdown code fences if the model wraps them anyway
        json_text = json_text.strip()
        if json_text.startswith("```"):
            json_text = "\n".join(json_text.split("\n")[1:])
        if json_text.endswith("```"):
            json_text = json_text[: json_text.rfind("```")]
        content_json = json.loads(json_text.strip())
    except (json.JSONDecodeError, RuntimeError):
        content_json = None

    return {
        "title": title,
        "content_markdown": content_md,
        "content_json": content_json,
    }
