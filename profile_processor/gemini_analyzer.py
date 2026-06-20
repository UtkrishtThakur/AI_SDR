
"""
gemini_analyzer.py
"""

from __future__ import annotations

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

PROMPTS_DIR = (
    Path(__file__).parent
    / "prompts"
)

PROMPT_FILES = {
    "internship":
        PROMPTS_DIR
        / "internship_prompt.txt",

    "clients":
        PROMPTS_DIR
        / "client_prompt.txt",
}

DEFAULT_TEMPERATURE = 0

DEFAULT_MAX_OUTPUT_TOKENS = 1024

MAX_RETRIES = 5


# --------------------------------------------------
# Load .env
# --------------------------------------------------

load_dotenv()

CLIENT = None


# --------------------------------------------------
# Client Initialization
# --------------------------------------------------

def ensure_client():

    global CLIENT

    if CLIENT is not None:
        return

    api_key = os.getenv(
        "GEMINI_API_KEY"
    )

    if not api_key:

        raise EnvironmentError(
            "GEMINI_API_KEY not found in .env"
        )

    CLIENT = genai.Client(
        api_key=api_key
    )


# --------------------------------------------------
# Prompt Loading
# --------------------------------------------------

def load_prompt(
    mode: str
) -> str:

    mode = (
        mode
        .strip()
        .lower()
    )

    prompt_path = (
        PROMPT_FILES
        .get(mode)
    )

    if prompt_path is None:

        raise ValueError(
            f"Unknown mode: {mode}"
        )

    if not prompt_path.exists():

        raise FileNotFoundError(
            f"Missing prompt file: {prompt_path}"
        )

    prompt = (
        prompt_path
        .read_text(
            encoding="utf-8"
        )
        .strip()
    )

    if not prompt:

        raise ValueError(
            "Prompt file is empty."
        )

    return prompt


# --------------------------------------------------
# JSON Extraction
# --------------------------------------------------

def extract_json(
    response_text: str
) -> dict[str, Any]:

    if not response_text:

        raise ValueError(
            "Gemini returned empty text."
        )

    text = response_text.strip()

    text = re.sub(
        r"^```json",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = text.replace(
        "```",
        ""
    )

    match = re.search(
        r"\{.*\}",
        text,
        re.DOTALL,
    )

    if match is None:

        logger.error(
            "RAW RESPONSE:\n%s",
            text,
        )

        raise ValueError(
            "No JSON object found."
        )

    try:

        data = json.loads(
            match.group()
        )

    except Exception as e:

        logger.error(
            "RAW RESPONSE:\n%s",
            text,
        )

        raise ValueError(
            f"Invalid JSON: {e}"
        )

    if not isinstance(
        data,
        dict,
    ):

        raise ValueError(
            "Top-level response must be a dictionary."
        )

    return data


# --------------------------------------------------
# Gemini Call
# --------------------------------------------------

def call_gemini(
    toon_payload: str,
    mode: str,
) -> dict[str, Any]:

    ensure_client()

    system_prompt = load_prompt(
        mode
    )

    logger.info(
        "Payload size: %d chars (~%d tokens)",
        len(toon_payload),
        len(toon_payload) // 4,
    )

    last_error = None

    for attempt in range(
        MAX_RETRIES
    ):

        try:

            logger.info(
                "Calling Gemini (%d/%d)",
                attempt + 1,
                MAX_RETRIES,
            )

            response = (
                CLIENT.models.generate_content(

                    model=
                        MODEL_NAME,

                    contents=
                        toon_payload,

                    config=
                        types.GenerateContentConfig(

                            system_instruction=
                                system_prompt,

                            temperature=
                                DEFAULT_TEMPERATURE,

                            max_output_tokens=
                                DEFAULT_MAX_OUTPUT_TOKENS,

                            response_mime_type=
                                "application/json",

                            thinking_config=
                                types.ThinkingConfig(
                                    thinking_budget=0
                                ),

                            automatic_function_calling=
                                types.AutomaticFunctionCallingConfig(
                                    disable=True
                                ),
                        ),
                )
            )

            if not response.candidates:

                raise ValueError(
                    "Gemini returned no candidates."
                )

            candidate = (
                response.candidates[0]
            )

            logger.info(
                "Finish reason: %s",
                candidate.finish_reason,
            )

            logger.info(
                "Safety ratings: %s",
                candidate.safety_ratings,
            )

            logger.info(
                "Usage metadata: %s",
                response.usage_metadata,
            )

            if not candidate.content.parts:

                raise ValueError(
                    "Gemini returned no text parts."
                )

            raw_text = (
                candidate
                .content
                .parts[0]
                .text
            )

            logger.info(
                "Response size: %d chars (~%d tokens)",
                len(raw_text),
                len(raw_text) // 4,
            )

            return extract_json(
                raw_text
            )

        except Exception as e:

            last_error = e

            wait_time = min(
                60,
                (2 ** attempt) * 5,
            )

            wait_time += random.uniform(
                0,
                3,
            )

            logger.warning(
                "Gemini failed: %s. Retrying in %.1f sec.",
                e,
                wait_time,
            )

            time.sleep(
                wait_time
            )

    raise RuntimeError(
        f"Gemini failed after "
        f"{MAX_RETRIES} attempts: "
        f"{last_error}"
    )


# --------------------------------------------------
# Public API
# --------------------------------------------------

def analyze_profile(
    toon_payload: str,
    mode: str,
) -> dict[str, Any]:

    result = call_gemini(
        toon_payload,
        mode,
    )

    logger.info(
        "Gemini analysis completed."
    )

    return result

