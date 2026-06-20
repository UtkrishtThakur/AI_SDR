"""
dork_generator/main.py
-----------------------
Pure orchestration entry-point for the dork_generator module.

Pipeline
--------
    data/combinations.json
        ↓  load_json()
    generate_client_dorks() | generate_internship_dorks()
        ↓  raw dorks
    select_high_value_dorks()
        ↓  scored + filtered
    dedupe_dorks()
        ↓  unique queries
    sort_by_score()
        ↓  descending by score
    enforce_platform_diversity()
        ↓  platform-capped
    keep_top_n()
        ↓  save_json()
    data/best_dorks.json

No business logic, scoring formulas, or template rendering lives here.
"""

import json
import logging
import pathlib
import sys
import time
from typing import Any

from client_dork_generator import generate_client_dorks
from internship_dork_generator import generate_internship_dorks
from scorer import select_high_value_dorks
from utils import (
    dedupe_dorks,
    enforce_platform_diversity,
    keep_top_n,
    sort_by_score,
)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

TOP_DORKS: int = 200
THRESHOLD: float = 0.82

_ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
_DATA_DIR = _ROOT_DIR / "data"

_COMBINATIONS_PATH = _DATA_DIR / "combinations.json"
_OUTPUT_PATH = _DATA_DIR / "best_dorks.json"


# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# I/O helpers
# ---------------------------------------------------------------------------

def load_json(path: pathlib.Path) -> Any:
    """Read and deserialise a JSON file from *path*.

    Parameters
    ----------
    path:
        Absolute or relative path to the JSON file.

    Returns
    -------
    Any
        The deserialised Python object (dict, list, etc.).

    Raises
    ------
    SystemExit
        If the file does not exist or contains invalid JSON, a descriptive
        error is logged and the process exits with code 1 so that upstream
        orchestrators can detect the failure.
    """
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        log.error("Input file not found: %s", path)
        sys.exit(1)
    except json.JSONDecodeError as exc:
        log.error("Invalid JSON in %s: %s", path, exc)
        sys.exit(1)


def save_json(data: Any, path: pathlib.Path) -> None:
    """Serialise *data* as pretty-printed JSON and write it to *path*.

    Parent directories are created automatically if they do not exist.

    Parameters
    ----------
    data:
        Any JSON-serialisable Python object.
    path:
        Destination file path.

    Raises
    ------
    SystemExit
        If the file cannot be written, a descriptive error is logged and the
        process exits with code 1.
    """
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
    except OSError as exc:
        log.error("Failed to write output file %s: %s", path, exc)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def run(seed: int | None = None) -> None:
    """Execute the full dork-generation pipeline.

    Parameters
    ----------
    seed:
        Master integer seed forwarded to every randomised step.  Pass
        ``None`` (the default) for exploratory, time-based behaviour.
    """
    start_time = time.perf_counter()

    # ------------------------------------------------------------------
    # 1. Load combinations
    # ------------------------------------------------------------------
    log.info("Loading combinations from %s", _COMBINATIONS_PATH)
    combinations_data: dict[str, Any] = load_json(_COMBINATIONS_PATH)

    mode: str = combinations_data.get("mode", "").strip().lower()
    combinations: list[dict[str, Any]] = combinations_data.get("combinations", [])

    log.info("Mode: %s  |  combinations loaded: %d", mode, len(combinations))

    if not combinations:
        log.warning("No combinations found — nothing to generate.")
        save_json([], _OUTPUT_PATH)
        return

    # ------------------------------------------------------------------
    # 2. Generate raw dorks
    # ------------------------------------------------------------------
    if mode == "clients":
        log.info("Running client dork generator …")
        raw_dorks: list[dict[str, Any]] = generate_client_dorks(
            combinations, seed=seed
        )
    elif mode == "internship":
        log.info("Running internship dork generator …")
        raw_dorks = generate_internship_dorks(combinations, seed=seed)
    else:
        log.error(
            "Unknown mode %r in combinations.json. Expected 'clients' or 'internship'.",
            mode,
        )
        sys.exit(1)

    log.info("Raw dorks generated: %d", len(raw_dorks))

    if not raw_dorks:
        log.warning("No raw dorks produced — saving empty output.")
        save_json([], _OUTPUT_PATH)
        return

    # ------------------------------------------------------------------
    # 3. Score and threshold filter
    # ------------------------------------------------------------------
    log.info("Scoring dorks (threshold=%.2f) …", THRESHOLD)
    scored_dorks: list[dict[str, Any]] = select_high_value_dorks(
        raw_dorks, threshold=THRESHOLD, seed=seed
    )
    log.info("Dorks after scoring / threshold filter: %d", len(scored_dorks))

    # ------------------------------------------------------------------
    # 4. Deduplicate
    # ------------------------------------------------------------------
    deduped_dorks: list[dict[str, Any]] = dedupe_dorks(scored_dorks)
    log.info("Dorks after deduplication: %d", len(deduped_dorks))

    # ------------------------------------------------------------------
    # 5. Sort descending by score
    # ------------------------------------------------------------------
    sorted_dorks: list[dict[str, Any]] = sort_by_score(deduped_dorks)

    # ------------------------------------------------------------------
    # 6. Enforce platform diversity
    # ------------------------------------------------------------------
    diverse_dorks: list[dict[str, Any]] = enforce_platform_diversity(sorted_dorks)
    log.info("Dorks after platform diversity filter: %d", len(diverse_dorks))

    # ------------------------------------------------------------------
    # 7. Keep top N
    # ------------------------------------------------------------------
    final_dorks: list[dict[str, Any]] = keep_top_n(diverse_dorks, TOP_DORKS)
    log.info("Final dorks to save: %d (cap=%d)", len(final_dorks), TOP_DORKS)

    # ------------------------------------------------------------------
    # 8. Save output
    # ------------------------------------------------------------------
    save_json(final_dorks, _OUTPUT_PATH)
    elapsed = time.perf_counter() - start_time
    log.info(
        "Saved %d dorks to %s  (%.2fs)",
        len(final_dorks),
        _OUTPUT_PATH,
        elapsed,
    )


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    run(seed=None)