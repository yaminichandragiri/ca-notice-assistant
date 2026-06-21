"""
Application configuration.
All settings centralised here — no magic strings scattered across modules.
"""

import os
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# ── Ollama / Gemma ─────────────────────────────────────────────────────
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gpt-oss:120b-cloud")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "120"))  # seconds

# ── Application ────────────────────────────────────────────────────────
APP_TITLE = "CA Notice Assistant"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = (
    "AI-powered tool for Chartered Accountants to analyse GST & Income Tax "
    "notices, generate draft responses, and manage compliance deadlines. "
    "Runs 100% locally — no client data leaves the premises."
)

# ── Deadline defaults (calendar days from notice date) ─────────────────
DEFAULT_DEADLINES = {
    "GST_SCN_73": 30,
    "GST_SCN_74": 30,
    "GST_ASMT10": 15,
    "GST_DRC01": 30,
    "GST_DRC01A": 15,
    "GST_REG17": 30,
    "IT_143_1": 30,
    "IT_143_2": 15,
    "IT_143_3": 30,
    "IT_144": 30,
    "IT_147_148": 30,
    "IT_156": 30,
    "IT_245": 30,
    "UNKNOWN": 30,
}
