"""
main.py
--------
Orchestration entry point for the profile_processor pipeline.

Pipeline:

config.json
+
data/resumes/<resume>

↓ parser

raw resume text

↓ compressor.py

TOON payload

↓ cache lookup

cache hit
    -> load cached response

cache miss
    -> Gemini
    -> save cache

↓ parsed_data.json
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from cache_manager import (
    cache_exists,
    generate_cache_key,
    load_cache,
    save_cache,
)

from compressor import build_toon

from gemini_analyzer import (
    analyze_profile,
)

from utils import (
    read_json,
    write_json_atomic,
)


# --------------------------------------------------
# Logging
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s "
        "[%(levelname)s] "
        "%(name)s: "
        "%(message)s"
    ),
)

logger = logging.getLogger(
    __name__
)


# --------------------------------------------------
# Paths
# --------------------------------------------------

ROOT_DIR = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)

CONFIG_PATH = (
    ROOT_DIR
    / "data"
    / "config.json"
)

RESUME_DIR = (
    ROOT_DIR
    / "data"
    / "resumes"
)

OUTPUT_PATH = (
    ROOT_DIR
    / "data"
    / "parsed_data.json"
)

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
}


# --------------------------------------------------
# Resume Helpers
# --------------------------------------------------

def find_resume() -> Path:

    if not RESUME_DIR.exists():

        raise FileNotFoundError(
            "data/resumes/ directory "
            "does not exist."
        )

    resumes = [
        file
        for file in RESUME_DIR.iterdir()
        if (
            file.is_file()
            and file.suffix.lower()
            in SUPPORTED_EXTENSIONS
        )
    ]

    if len(resumes) == 0:

        raise FileNotFoundError(
            "No resume found inside "
            "data/resumes/"
        )

    if len(resumes) > 1:

        raise ValueError(
            "Multiple resumes found. "
            "Keep only one resume "
            "inside data/resumes/"
        )

    return resumes[0]


def parse_resume(
    resume_path: Path,
) -> str:

    suffix = (
        resume_path
        .suffix
        .lower()
    )

    if suffix == ".pdf":

        from parsers.pdf_parser import (
            extract_pdf_text,
        )

        return extract_pdf_text(
            resume_path
        )

    if suffix == ".docx":

        from parsers.docx_parser import (
            extract_docx_text,
        )

        return extract_docx_text(
            resume_path
        )

    raise ValueError(
        f"Unsupported resume type: "
        f"{suffix}"
    )


# --------------------------------------------------
# Main Pipeline
# --------------------------------------------------

def run() -> None:

    logger.info(
        "Loading config..."
    )

    config = read_json(
        CONFIG_PATH
    )

    mode = config.get(
        "mode"
    )

    if not mode:

        raise ValueError(
            "Missing 'mode' "
            "in config.json"
        )

    logger.info(
        "Searching for resume..."
    )

    resume_path = find_resume()

    logger.info(
        "Resume found: %s",
        resume_path.name,
    )

    logger.info(
        "Extracting resume text..."
    )

    raw_text = parse_resume(
        resume_path
    )

    if not raw_text.strip():

        raise ValueError(
            "Resume text is empty."
        )

    logger.info(
        "Building TOON payload..."
    )

    toon_payload = build_toon(
        raw_text,
        config,
    )

    logger.info(
        "Generating cache key..."
    )

    cache_key = generate_cache_key(
        toon_payload,
        mode,
    )

    if cache_exists(
        cache_key
    ):

        logger.info(
            "Cache hit."
        )

        cached = load_cache(
            cache_key
        )

        result = cached[
            "response"
        ]

    else:

        logger.info(
            "Cache miss. "
            "Calling Gemini..."
        )

        result = analyze_profile(
            toon_payload,
            mode,
        )

        save_cache(
            cache_key,
            result,
            mode,
        )

        logger.info(
            "Response saved "
            "to cache."
        )

    logger.info(
        "Writing parsed_data.json..."
    )

    write_json_atomic(
        OUTPUT_PATH,
        result,
    )

    logger.info(
        "Profile processing "
        "completed successfully."
    )


# --------------------------------------------------
# Entry Point
# --------------------------------------------------

if __name__ == "__main__":

    try:

        run()

    except Exception as e:

        logger.exception(
            "Fatal error: %s",
            e,
        )

        sys.exit(
            1
        )