"""
compressor.py
-------------
Converts raw resume text + config into a compact TOON representation.

Responsibilities:
- normalize text
- compress whitespace
- truncate excessively large sections
- serialize resume + config into TOON

No intelligence.
No keyword extraction.
No service inference.
"""

from __future__ import annotations

import re
from typing import Any

MAX_RESUME_CHARS = 12000
MAX_VALUE_CHARS = 500


def _clean_text(text: str) -> str:
    """
    Normalize whitespace and remove null bytes.
    """
    if not text:
        return ""

    text = text.replace("\x00", " ")
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def _truncate(text: str, limit: int) -> str:
    """
    Truncate large text while preserving beginning.
    """
    text = text.strip()

    if len(text) <= limit:
        return text

    return text[:limit] + "\n...[TRUNCATED]"


def _flatten_value(value: Any) -> str:
    """
    Convert config values into a compact string.
    """

    if value is None:
        return ""

    if isinstance(value, list):
        return "; ".join(str(x).strip() for x in value if str(x).strip())

    if isinstance(value, dict):
        parts = []

        for key, val in value.items():
            val = _flatten_value(val)

            if val:
                parts.append(f"{key}={val}")

        return "; ".join(parts)

    return str(value).strip()


def build_toon(
    resume_text: str,
    config: dict[str, Any]
) -> str:
    """
    Build TOON representation for Gemini.

    Parameters
    ----------
    resume_text:
        Raw extracted resume text.

    config:
        Loaded config.json.

    Returns
    -------
    str
        Compact TOON payload.
    """

    resume_text = _clean_text(resume_text)
    resume_text = _truncate(
        resume_text,
        MAX_RESUME_CHARS
    )

    lines: list[str] = []

    # ------------------------------------------------------------------
    # Resume section
    # ------------------------------------------------------------------

    lines.append("=== RESUME ===")
    lines.append("")

    lines.append("TEXT")
    lines.append(resume_text)

    lines.append("")
    lines.append("=== CONFIG ===")
    lines.append("")

    lines.append("KEY|VALUE")

    for key, value in config.items():

        value_str = _flatten_value(value)

        value_str = _truncate(
            value_str,
            MAX_VALUE_CHARS
        )

        lines.append(
            f"{key}|{value_str}"
        )

    return "\n".join(lines)