"""
Ollama integration.

All LLM calls go through this module.
We use Ollama's native structured outputs (JSON schema via the `format` field) 
to ensure the LLM strictly adheres to our Pydantic schemas.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import requests

from backend.config import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT
from backend.engine.prompt import build_analysis_prompt, build_draft_prompt
from backend.models.schemas import NoticeAnalysis, DraftResponse

logger = logging.getLogger(__name__)


class OllamaError(Exception):
    """Raised when Ollama returns an error or is unreachable."""


# ── Low-level Ollama API ──────────────────────────────────────────────

def _call_ollama(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
    max_tokens: int = 4096,
    response_schema: dict | None = None,
) -> str:
    """
    Send a prompt to Ollama and return the generated text.
    If response_schema is provided, Ollama forces the output to match it.
    """
    url = f"{OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": user_prompt,
        "system": system_prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens,
        },
    }

    if response_schema:
        payload["format"] = response_schema

    logger.info("Calling Ollama model=%s, prompt_len=%d, structured=%s", 
                OLLAMA_MODEL, len(user_prompt), bool(response_schema))

    try:
        resp = requests.post(url, json=payload, timeout=OLLAMA_TIMEOUT)
        resp.raise_for_status()
    except requests.ConnectionError:
        raise OllamaError(
            f"Cannot connect to Ollama at {OLLAMA_BASE_URL}. "
            "Is Ollama running? Start it with: ollama serve"
        )
    except requests.Timeout:
        raise OllamaError(
            f"Ollama request timed out after {OLLAMA_TIMEOUT}s. "
            "The model may be loading or the notice is too long."
        )
    except requests.HTTPError as exc:
        raise OllamaError(f"Ollama HTTP error: {exc}")

    data = resp.json()
    response_text = data.get("response", "")

    if not response_text.strip():
        raise OllamaError("Ollama returned an empty response.")

    logger.info("Ollama response received, length=%d", len(response_text))
    return response_text


def _extract_json(text: str) -> dict[str, Any]:
    """Parse JSON. With strict structured output, this rarely fails."""
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        logger.error("Failed to parse JSON from LLM output: %s", text[:500])
        raise OllamaError(f"LLM did not return valid JSON. Parse error: {exc}")


# ── High-level functions ──────────────────────────────────────────────

def analyse_notice(notice_text: str) -> dict[str, Any]:
    """
    Analyse a notice and return strictly structured JSON data matching NoticeAnalysis.
    """
    system_prompt, user_prompt = build_analysis_prompt(notice_text)
    
    # Generate strict JSON Schema from our Pydantic model
    schema = NoticeAnalysis.model_json_schema()
    
    raw_response = _call_ollama(
        system_prompt, 
        user_prompt, 
        temperature=0.1, 
        max_tokens=2048,
        response_schema=schema
    )
    
    return _extract_json(raw_response)


def draft_response(notice_text: str, analysis: dict) -> dict[str, Any]:
    """
    Generate a strictly structured draft response matching DraftResponse.
    """
    system_prompt, user_prompt = build_draft_prompt(notice_text, analysis)
    
    # Generate strict JSON Schema from our Pydantic model
    schema = DraftResponse.model_json_schema()

    raw_response = _call_ollama(
        system_prompt, 
        user_prompt, 
        temperature=0.3, 
        max_tokens=4096,
        response_schema=schema
    )
    
    result = _extract_json(raw_response)
    
    # Enforce standard disclaimer regardless of what the LLM generated
    result["disclaimer"] = (
        "DISCLAIMER: This is an AI-generated draft. It must be reviewed, "
        "edited, and approved by a qualified Chartered Accountant before "
        "submission. This tool does not replace professional legal judgment."
    )
    return result


# ── Health check ──────────────────────────────────────────────────────

def check_ollama_health() -> tuple[bool, bool]:
    """
    Check if Ollama is reachable and the configured model is available.
    """
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        resp.raise_for_status()
        reachable = True
    except Exception:
        return False, False

    try:
        data = resp.json()
        models = [m.get("name", "") for m in data.get("models", [])]
        # Check if our model is available
        model_available = any(
            OLLAMA_MODEL in m or m.startswith(OLLAMA_MODEL.split(":")[0])
            for m in models
        )
        return reachable, model_available
    except Exception:
        return reachable, False
