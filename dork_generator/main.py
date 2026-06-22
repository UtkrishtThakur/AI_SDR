"""
main.py

parsed_data.json + config.json
        ↓
generator
        ↓
raw dorks
        ↓
scorer
        ↓
randomizer
        ↓
data/best_dorks.json
"""

from __future__ import annotations

import json
import logging
import time
from datetime import UTC, datetime
from pathlib import Path
from pprint import pprint
from typing import Any

from client_dork_generator import generate_client_dorks
from internship_dork_generator import generate_internship_dorks
from scorer import select_top_dorks
from randomizer import diversify_dorks


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "data" / "parsed_data.json"
CONFIG_FILE = ROOT / "data" / "config.json"
OUTPUT_FILE = ROOT / "data" / "best_dorks.json"

TOP_DORKS = 200


def load_json(path: Path) -> dict[str, Any]:
    log.info("Loading %s", path)

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path}, got {type(data).__name__}")

    return data


def load_optional_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        log.warning("Optional config file not found: %s", path)
        return {}

    try:
        return load_json(path)
    except Exception:
        log.exception("Failed to load optional config file: %s", path)
        return {}


def save_json(data: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    log.info("Saved output to %s", path)


def generate_dorks(
    parsed_data: dict[str, Any],
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    mode = (
        str(parsed_data.get("mode") or config.get("mode") or "")
        .strip()
        .lower()
    )

    log.info("Mode detected: %s", mode)

    if mode == "clients":
        log.info("Running client dork generator...")
        return generate_client_dorks(parsed_data, config=config)

    if mode == "internship":
        log.info("Running internship dork generator...")
        return generate_internship_dorks(parsed_data, config=config)

    raise ValueError(f"Unknown mode: {mode!r}")


def run() -> None:
    start = time.perf_counter()

    parsed_data = load_json(INPUT_FILE)
    config = load_optional_json(CONFIG_FILE)

    raw_dorks = generate_dorks(
        parsed_data=parsed_data,
        config=config,
    )

    log.info("Generated %d raw dorks", len(raw_dorks))

    if not raw_dorks:
        raise RuntimeError("No raw dorks generated.")

    log.info("Top 5 raw dorks:")
    pprint(raw_dorks[:5])

    log.info("Scoring dorks...")
    ranked_dorks = select_top_dorks(
        raw_dorks,
        limit=TOP_DORKS,
    )

    log.info("Top scored dorks: %d", len(ranked_dorks))

    log.info("Applying randomizer...")
    final_dorks = diversify_dorks(
        ranked_dorks,
        limit=TOP_DORKS,
    )

    log.info("Final dorks: %d", len(final_dorks))

    if not final_dorks:
        raise RuntimeError("Final dorks are empty.")

    mode = (
        str(parsed_data.get("mode") or config.get("mode") or "")
        .strip()
        .lower()
    )

    output = {
        "mode": mode,
        "count": len(final_dorks),
        "timestamp": datetime.now(UTC).isoformat(),
        "inputs": {
            "parsed_data": parsed_data,
            "config": config,
        },
        "dorks": final_dorks,
    }

    save_json(output, OUTPUT_FILE)

    elapsed = time.perf_counter() - start
    log.info("Finished successfully (%.2fs)", elapsed)


if __name__ == "__main__":
    try:
        run()
    except Exception:
        log.exception("Dork generation failed")
        raise