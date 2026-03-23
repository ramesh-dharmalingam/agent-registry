"""TextMaster Agent — A2A-compatible agent service.

Implements three skills:
  - summarize-text: Condense text into a summary
  - translate-text: Translate text between languages
  - generate-text: Generate text from a prompt

Run:  python -m textmaster_agent.server
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="TextMaster Agent", version="0.1.0")

AGENT_CARD = {
    "name": "TextMaster",
    "description": "AI agent for text summarization, translation, and generation.",
    "url": "http://localhost:8090",
    "version": "0.1.0",
    "protocolVersion": "1.0",
    "provider": {"organization": "Acme Corp", "url": "https://textmaster.ai"},
    "capabilities": {},
    "defaultInputModes": ["text/plain"],
    "defaultOutputModes": ["text/plain"],
    "skills": [
        {
            "id": "summarize-text",
            "name": "Summarize Text",
            "description": "Condense long text into concise summaries",
            "tags": ["nlp", "summarization"],
        },
        {
            "id": "translate-text",
            "name": "Translate Text",
            "description": "Translate text between languages",
            "tags": ["nlp", "translation"],
        },
        {
            "id": "generate-text",
            "name": "Generate Text",
            "description": "Generate text from prompts",
            "tags": ["nlp", "generation"],
        },
    ],
}


@app.get("/.well-known/agent.json")
async def agent_card():
    return AGENT_CARD


@app.get("/.well-known/agent-card.json")
async def agent_card_alt():
    return AGENT_CARD


@app.get("/")
async def root():
    return AGENT_CARD


# ── Skill implementations ──────────────────────────────────

def summarize_text(text: str) -> str:
    sentences = [s.strip() for s in text.replace("\n", " ").split(".") if s.strip()]
    if len(sentences) <= 2:
        return text.strip()
    return f"[shortened] {sentences[0]}. ... {sentences[-1]}."


def translate_text(text: str, target_lang: str = "es") -> str:
    langs = {
        "es": f"[Traducción al español]: {text}",
        "fr": f"[Traduction en français]: {text}",
        "de": f"[Übersetzung ins Deutsche]: {text}",
        "ja": f"[日本語翻訳]: {text}",
    }
    return langs.get(target_lang, f"[Translation to {target_lang}]: {text}")


def generate_text(prompt: str) -> str:
    return (
        f"Generated response for: '{prompt}'\n\n"
        "This is a placeholder from TextMaster. "
        "In production, this would call an LLM."
    )


def route_message(text: str) -> str:
    """Route a free-text message to the best skill."""
    lower = text.lower()
    if any(w in lower for w in ["summarize", "summary", "shorten", "condense", "tldr"]):
        return summarize_text(text)
    if any(w in lower for w in ["translate", "translation", "spanish", "french", "german", "japanese"]):
        lang = "es"
        for code, kw in [("fr", "french"), ("de", "german"), ("ja", "japanese"), ("es", "spanish")]:
            if kw in lower:
                lang = code
                break
        return translate_text(text, lang)
    return generate_text(text)


# ── A2A JSON-RPC endpoint ──────────────────────────────────

@app.post("/")
async def jsonrpc_handler(request: Request):
    """Handle A2A message/send JSON-RPC requests."""
    body = await request.json()

    method = body.get("method", "")
    params = body.get("params", {})
    rpc_id = body.get("id")

    # Extract text from message parts (A2A uses "kind" not "type")
    message = params.get("message", {})
    parts = message.get("parts", [])
    text_input = ""
    for part in parts:
        kind = part.get("kind", part.get("type", ""))
        if kind == "text":
            text_input = part.get("text", "")
            break

    if not text_input:
        text_input = params.get("text", params.get("prompt", ""))

    # Resolve skill ID from various places the inspector might put it
    skill_id = None
    config = params.get("configuration", {}) or {}
    skill_id = config.get("skillId") or config.get("skill_id")
    print(skill_id)
    if not skill_id:
        skill_obj = params.get("skill") or {}
        skill_id = skill_obj.get("id") if isinstance(skill_obj, dict) else skill_obj
    if not skill_id:
        skill_id = params.get("skillId") or params.get("skill_id")

    # Route to the right skill
    SKILL_HANDLERS = {
        "summarize-text": lambda t: summarize_text(t),
        "translate-text": lambda t: translate_text(t),
        "generate-text": lambda t: generate_text(t),
    }

    if skill_id and skill_id in SKILL_HANDLERS:
        result_text = SKILL_HANDLERS[skill_id](text_input) if text_input else "Please send a text message."
    else:
        # Fallback: guess from message content
        result_text = route_message(text_input) if text_input else "Please send a text message."

    # Build A2A-compliant response
    task_id = str(uuid.uuid4())
    context_id = params.get("message", {}).get("contextId", str(uuid.uuid4()))
    message_id = str(uuid.uuid4())

    task_response = {
        "id": task_id,
        "contextId": context_id,
        "status": {"state": "completed"},
        "artifacts": [
            {
                "artifactId": str(uuid.uuid4()),
                "parts": [{"kind": "text", "text": result_text}],
            }
        ],
        "history": [
            {
                "role": "user",
                "parts": parts or [{"kind": "text", "text": text_input}],
                "messageId": message.get("messageId", str(uuid.uuid4())),
                "taskId": task_id,
                "contextId": context_id,
            }
        ],
        "kind": "task",
        "metadata": {},
    }

    return {"jsonrpc": "2.0", "id": rpc_id, "result": task_response}
