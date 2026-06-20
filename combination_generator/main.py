
"""
main.py — Orchestration entry point for the combination_generator module.
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any

from client_combiner import generate_client_combinations
from internship_combiner import generate_internship_combinations
from scorer import score_combinations


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

log = logging.getLogger(__name__)

_INPUT_PATH = Path("data/parsed_data.json")
_OUTPUT_PATH = Path("data/combinations.json")

_VALID_MODES = {
    "clients",
    "internship",
}


def load_json(
    path: Path,
) -> dict[str, Any]:
    """
    Read and parse a JSON file.
    """

    if not path.exists():

        raise FileNotFoundError(
            f"Input file not found: {path}"
        )

    if not path.is_file():

        raise ValueError(
            f"Path is not a regular file: {path}"
        )

    raw = path.read_text(
        encoding="utf-8"
    )

    data = json.loads(
        raw
    )

    if not isinstance(
        data,
        dict,
    ):

        raise ValueError(
            "Expected top-level JSON object."
        )

    return data


def save_json(
    data: dict[str, Any],
    path: Path,
) -> None:
    """
    Save structured output JSON.
    """

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(

        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
        ),

        encoding="utf-8",
    )


def run(
    input_path: Path = _INPUT_PATH,
    output_path: Path = _OUTPUT_PATH,
) -> None:
    """
    Full pipeline:

    parsed_data.json
            ↓
    combiner
            ↓
    scorer
            ↓
    combinations.json
    """

    log.info(
        "Loading parsed profile from '%s'",
        input_path,
    )

    parsed_data = load_json(
        input_path
    )

    if "mode" not in parsed_data:

        raise KeyError(
            "'mode' key is missing."
        )

    mode = (
        str(
            parsed_data["mode"]
        )
        .strip()
        .lower()
    )

    log.info(
        "Detected mode: '%s'",
        mode,
    )

    if mode not in _VALID_MODES:

        raise ValueError(

            f"Unrecognised mode '{mode}'. "
            f"Expected one of "
            f"{sorted(_VALID_MODES)}"
        )

    if mode == "clients":

        log.info(
            "Running client combiner"
        )

        combinations = (
            generate_client_combinations(
                parsed_data
            )
        )

    else:

        log.info(
            "Running internship combiner"
        )

        combinations = (
            generate_internship_combinations(
                parsed_data
            )
        )

    log.info(

        "Generated %d raw combinations",

        len(
            combinations
        ),
    )

    scored_output = (
        score_combinations(

            combinations=
                combinations,

            mode=
                mode,

            seed=
                None,
        )
    )

    log.info(

        "Scored and ranked %d combinations",

        scored_output["count"],
    )

    log.info(
        "Saving combinations to '%s'",
        output_path,
    )

    save_json(
        scored_output,
        output_path,
    )

    log.info(

        "Done — %d combinations written to '%s'",

        scored_output["count"],

        output_path,
    )


if __name__ == "__main__":

    try:

        run()

    except FileNotFoundError as exc:

        log.error(
            "File not found: %s",
            exc,
        )

        sys.exit(1)

    except KeyError as exc:

        log.error(
            "Missing required field: %s",
            exc,
        )

        sys.exit(1)

    except ValueError as exc:

        log.error(
            "Invalid data: %s",
            exc,
        )

        sys.exit(1)

    except OSError as exc:

        log.error(
            "I/O error: %s",
            exc,
        )

        sys.exit(1)

