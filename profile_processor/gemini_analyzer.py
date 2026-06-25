"""
gemini_analyzer.py
"""

from __future__ import annotations

import copy
import json
import logging
import os
import random
import re
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types


logger = logging.getLogger(__name__)


# --------------------------------------------------
# Constants
# --------------------------------------------------

MODEL_NAME = "gemini-2.5-flash"

PROMPTS_DIR = Path(__file__).parent / "prompts"

PROMPT_FILES = {
    "internship": [
        PROMPTS_DIR / "internship_prompt1.txt",
        PROMPTS_DIR / "internship_prompt2.txt",
    ],
    "clients": [
        PROMPTS_DIR / "client_prompt1.txt",
        PROMPTS_DIR / "client_prompt2.txt",
    ],
}

DEFAULT_TEMPERATURE = 0
DEFAULT_MAX_OUTPUT_TOKENS = 4096
MAX_RETRIES = 5


# --------------------------------------------------
# Load .env
# --------------------------------------------------

load_dotenv()

CLIENT = None


# --------------------------------------------------
# Client Initialization
# --------------------------------------------------

def ensure_client() -> None:
    global CLIENT

    if CLIENT is not None:
        return

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY not found in .env")

    CLIENT = genai.Client(api_key=api_key)


# --------------------------------------------------
# Prompt Loading
# --------------------------------------------------

def load_prompts(mode: str) -> list[str]:
    mode = mode.strip().lower()

    prompt_paths = PROMPT_FILES.get(mode)
    if prompt_paths is None:
        raise ValueError(f"Unknown mode: {mode}")

    prompts: list[str] = []

    for prompt_path in prompt_paths:
        if not prompt_path.exists():
            raise FileNotFoundError(f"Missing prompt file: {prompt_path}")

        prompt = prompt_path.read_text(encoding="utf-8").strip()
        if not prompt:
            raise ValueError(f"Prompt file is empty: {prompt_path}")

        prompts.append(prompt)

    if len(prompts) != 2:
        raise ValueError(f"Expected exactly 2 prompts for mode={mode}, got {len(prompts)}")

    return prompts


# --------------------------------------------------
# JSON Extraction
# --------------------------------------------------

def extract_json(response_text: str) -> dict[str, Any]:
    if not response_text:
        raise ValueError("Gemini returned empty text.")

    text = response_text.strip()
    text = re.sub(r"^```json", "", text, flags=re.IGNORECASE).strip()
    text = text.replace("```", "").strip()

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match is None:
        logger.error("RAW RESPONSE:\n%s", text)
        raise ValueError("No JSON object found.")

    try:
        data = json.loads(match.group())
    except Exception as e:
        logger.error("RAW RESPONSE:\n%s", text)
        raise ValueError(f"Invalid JSON: {e}")

    if not isinstance(data, dict):
        raise ValueError("Top-level response must be a dictionary.")

    return data


# --------------------------------------------------
# Helpers for merging two call outputs
# --------------------------------------------------

def _dedupe_strings(values: list[Any]) -> list[Any]:
    seen = set()
    out = []

    for v in values:
        key = json.dumps(v, sort_keys=True, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
        if key in seen:
            continue
        seen.add(key)
        out.append(v)

    return out


def _merge_cluster_lists(a: list[Any], b: list[Any]) -> list[Any]:
    """
    Merge lists of objects like:
      {"canonical": "...", "variants": [...]}
    by canonical, combining variants.
    """
    merged: dict[str, dict[str, Any]] = {}
    passthrough: list[Any] = []

    for item in a + b:
        if isinstance(item, dict) and "canonical" in item:
            canonical = str(item.get("canonical", "")).strip()
            if not canonical:
                continue

            existing = merged.get(canonical)
            if existing is None:
                merged[canonical] = copy.deepcopy(item)
                if "variants" in merged[canonical] and isinstance(merged[canonical]["variants"], list):
                    merged[canonical]["variants"] = _dedupe_strings(merged[canonical]["variants"])
            else:
                # Merge variants
                existing_variants = existing.get("variants", [])
                new_variants = item.get("variants", [])
                if not isinstance(existing_variants, list):
                    existing_variants = []
                if not isinstance(new_variants, list):
                    new_variants = []
                existing["variants"] = _dedupe_strings(existing_variants + new_variants)

                # Preserve any extra keys from later items if missing
                for k, v in item.items():
                    if k not in existing or existing[k] in (None, "", []):
                        existing[k] = copy.deepcopy(v)
        else:
            passthrough.append(item)

    return list(merged.values()) + _dedupe_strings(passthrough)


def merge_outputs(outputs: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Merge two Gemini outputs into one result.
    """
    if not outputs:
        return {}

    merged: dict[str, Any] = {}

    # Start with the first output as a base
    for key, value in outputs[0].items():
        merged[key] = copy.deepcopy(value)

    for other in outputs[1:]:
        for key, value in other.items():
            if key not in merged:
                merged[key] = copy.deepcopy(value)
                continue

            a = merged[key]
            b = value

            # Merge lists
            if isinstance(a, list) and isinstance(b, list):
                if a and isinstance(a[0], dict) and "canonical" in a[0]:
                    merged[key] = _merge_cluster_lists(a, b)
                else:
                    merged[key] = _dedupe_strings(a + b)

            # Merge dicts
            elif isinstance(a, dict) and isinstance(b, dict):
                tmp = copy.deepcopy(a)
                for sub_key, sub_val in b.items():
                    if sub_key not in tmp:
                        tmp[sub_key] = copy.deepcopy(sub_val)
                    else:
                        if isinstance(tmp[sub_key], list) and isinstance(sub_val, list):
                            tmp[sub_key] = _dedupe_strings(tmp[sub_key] + sub_val)
                        elif tmp[sub_key] in (None, "", []):
                            tmp[sub_key] = copy.deepcopy(sub_val)
                merged[key] = tmp

            # Prefer non-empty later values when earlier is empty
            else:
                if a in (None, "", []):
                    merged[key] = copy.deepcopy(b)

    return merged


# --------------------------------------------------
# Gemini Call
# --------------------------------------------------

def call_gemini(
    toon_payload: str,
    system_prompt: str,
) -> dict[str, Any]:
    ensure_client()

    logger.info(
        "Payload size: %d chars (~%d tokens)",
        len(toon_payload),
        len(toon_payload) // 4,
    )

    last_error = None

    for attempt in range(MAX_RETRIES):
        try:
            logger.info("Calling Gemini (%d/%d)", attempt + 1, MAX_RETRIES)

            response = CLIENT.models.generate_content(
                model=MODEL_NAME,
                contents=toon_payload,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=DEFAULT_TEMPERATURE,
                    max_output_tokens=DEFAULT_MAX_OUTPUT_TOKENS,
                    response_mime_type="application/json",
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                    automatic_function_calling=types.AutomaticFunctionCallingConfig(
                        disable=True
                    ),
                ),
            )

            if not response.candidates:
                raise ValueError("Gemini returned no candidates.")

            candidate = response.candidates[0]

            logger.info("Finish reason: %s", candidate.finish_reason)
            logger.info("Safety ratings: %s", candidate.safety_ratings)
            logger.info("Usage metadata: %s", response.usage_metadata)

            if not candidate.content.parts:
                raise ValueError("Gemini returned no text parts.")

            raw_text = candidate.content.parts[0].text

            logger.info(
                "Response size: %d chars (~%d tokens)",
                len(raw_text),
                len(raw_text) // 4,
            )

            return extract_json(raw_text)

        except Exception as e:
            last_error = e
            wait_time = min(60, (2 ** attempt) * 5)
            wait_time += random.uniform(0, 3)

            logger.warning(
                "Gemini failed: %s. Retrying in %.1f sec.",
                e,
                wait_time,
            )
            time.sleep(wait_time)

    raise RuntimeError(
        f"Gemini failed after {MAX_RETRIES} attempts: {last_error}"
    )


# --------------------------------------------------
# Public API
# --------------------------------------------------

def analyze_profile(
    toon_payload: str,
    mode: str,
) -> dict[str, Any]:
    prompts = load_prompts(mode)

    call_outputs: list[dict[str, Any]] = []

    for idx, prompt in enumerate(prompts, start=1):
        logger.info("Running Gemini call %d/2 for mode=%s", idx, mode)
        result = call_gemini(
            toon_payload=toon_payload,
            system_prompt=prompt,
        )
        call_outputs.append(result)

    merged = merge_outputs(call_outputs)
    logger.info("Gemini analysis completed with 2 calls.")

    return merged