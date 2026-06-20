
"""
scorer.py — Heuristic scoring for combination dicts.
"""

import random
import time
from typing import Any

from utils import limit_combinations


# --------------------------------------------------
# Score weights
# --------------------------------------------------

_WEIGHT_STRENGTH = 0.70
_WEIGHT_RICHNESS = 0.25
_WEIGHT_RANDOMNESS = 0.05

_MAX_COMBINATIONS = 100


# --------------------------------------------------
# Richness score
# --------------------------------------------------

def _richness_score(
    combo: dict[str, Any]
) -> float:
    """
    Richness based on number of fields.

    4+ fields -> 1.0
    3 fields  -> 0.9
    2 fields  -> 0.7
    1 field   -> 0.4
    """

    field_count = len(
        combo.get(
            "combination",
            {},
        )
    )

    if field_count >= 4:
        return 1.0

    if field_count == 3:
        return 0.9

    if field_count == 2:
        return 0.7

    if field_count == 1:
        return 0.4

    return 0.0


# --------------------------------------------------
# Random score
# --------------------------------------------------

def _random_score(
    rng: random.Random
) -> float:
    """
    Small random component.
    """

    return rng.random()


# --------------------------------------------------
# Main scorer
# --------------------------------------------------

def score_combinations(
    combinations: list[dict[str, Any]],
    mode: str,
    seed: int | None = 42,
) -> dict[str, Any]:
    """
    Score combinations and return structured output.

    Returns:

    {
        "mode": "...",
        "seed": ...,
        "count": ...,
        "timestamp": ...,
        "combinations": [...]
    }
    """

    if seed is None:

        seed = (
            time.time_ns()
            % (2**32)
        )

    if not combinations:

        return {

            "mode":
                mode,

            "seed":
                seed,

            "count":
                0,

            "timestamp":
                time.time(),

            "combinations":
                [],
        }

    rng = random.Random(
        seed
    )

    scored: list[
        dict[str, Any]
    ] = []

    for combo in combinations:

        copy = dict(
            combo
        )

        s_strength = (
            copy.get(
                "strength",
                0.0,
            )
        )

        s_richness = (
            _richness_score(
                copy
            )
        )

        s_random = (
            _random_score(
                rng
            )
        )

        final_score = (

            s_strength
            * _WEIGHT_STRENGTH

            + s_richness
            * _WEIGHT_RICHNESS

            + s_random
            * _WEIGHT_RANDOMNESS
        )

        copy["score"] = round(

            max(
                0.0,
                min(
                    1.0,
                    final_score,
                ),
            ),

            6,
        )

        scored.append(
            copy
        )

    # ------------------------------
    # Sort
    # ------------------------------

    scored.sort(

        key=lambda c: (

            c["score"],

            len(
                c.get(
                    "combination",
                    {},
                )
            ),
        ),

        reverse=True,
    )

    scored = limit_combinations(

        scored,

        _MAX_COMBINATIONS,
    )

    return {

        "mode":
            mode,

        "seed":
            seed,

        "count":
            len(
                scored
            ),

        "timestamp":
            time.time(),

        "combinations":
            scored,
    }

