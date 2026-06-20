"""
dork_generator/scorer.py
-------------------------
Scores raw dorks and selects only high-value ones.

Pipeline position:
    client_dork_generator / internship_dork_generator
        ↓
    raw dorks
        ↓
    scorer.py   ← score → sort → threshold filter
        ↓
    utils.py / main.py

Scoring formula
---------------
    score = 0.40 * source_score
          + 0.35 * platform_weight
          + 0.20 * specificity_score
          + 0.05 * random_score

Result is clamped to [0.0, 1.0].

All functions are pure: they never mutate their inputs.
Behaviour is deterministic when an integer seed is supplied and exploratory
(time-based) when seed=None.
"""

import random
import time
from typing import Any

from client_templates import PLATFORM_WEIGHTS as _CLIENT_WEIGHTS
from internship_templates import PLATFORM_WEIGHTS as _INTERNSHIP_WEIGHTS


# ---------------------------------------------------------------------------
# Fallback weight for platforms not present in either template file.
# ---------------------------------------------------------------------------
_DEFAULT_PLATFORM_WEIGHT: float = 0.50


# ---------------------------------------------------------------------------
# Specificity score lookup
# ---------------------------------------------------------------------------

_SPECIFICITY_MAP: dict[int, float] = {
    0: 0.0,
    1: 0.4,
    2: 0.7,
    3: 0.9,
}
_SPECIFICITY_MAX_SCORE: float = 1.0   # 4+ fields


# ---------------------------------------------------------------------------
# 0. get_platform_weight
# ---------------------------------------------------------------------------

def get_platform_weight(platform: str, source_mode: str) -> float:
    """Return the platform weight based on the generation mode.

    Parameters
    ----------
    platform:
        Platform identifier, e.g. "linkedin" or "greenhouse".
    source_mode:
        "clients" or "internship".

    Returns
    -------
    float
        Weight from the corresponding template group, or _DEFAULT_PLATFORM_WEIGHT.
    """
    if source_mode == "clients":
        return _CLIENT_WEIGHTS.get(platform, _DEFAULT_PLATFORM_WEIGHT)
    elif source_mode == "internship":
        return _INTERNSHIP_WEIGHTS.get(platform, _DEFAULT_PLATFORM_WEIGHT)
    return _DEFAULT_PLATFORM_WEIGHT


# ---------------------------------------------------------------------------
# 1. specificity_score
# ---------------------------------------------------------------------------

def specificity_score(fields_used: int) -> float:
    """Return a specificity score based on the number of fields used in a dork.

    More fields means the query targets a narrower, higher-intent audience,
    so it is rewarded with a higher score.
    """
    if fields_used >= 4:
        return _SPECIFICITY_MAX_SCORE
    return _SPECIFICITY_MAP.get(fields_used, 0.0)


# ---------------------------------------------------------------------------
# 2. random_score
# ---------------------------------------------------------------------------

def random_score(seed: int | None = None) -> float:
    """Return a small random exploration bonus in [0.0, 0.10]."""
    resolved_seed: int = seed if seed is not None else time.time_ns()
    rng = random.Random(resolved_seed)
    return rng.uniform(0.0, 0.10)


# ---------------------------------------------------------------------------
# 3. compute_score
# ---------------------------------------------------------------------------

def compute_score(
    source_score: float,
    platform: str,
    fields_used: int,
    source_mode: str,
    seed: int | None = None,
) -> float:
    """Compute the composite quality score for a single dork.

    Formula
    -------
    ::

        score = 0.40 * source_score
              + 0.35 * platform_weight
              + 0.20 * specificity_score(fields_used)
              + 0.05 * random_score(seed)

    The result is clamped to [0.0, 1.0].
    """
    platform_weight: float = get_platform_weight(platform, source_mode)
    spec: float = specificity_score(fields_used)
    rand: float = random_score(seed)

    raw: float = (
        0.40 * source_score
        + 0.35 * platform_weight
        + 0.20 * spec
        + 0.05 * rand
    )
    return max(0.0, min(1.0, raw))


# ---------------------------------------------------------------------------
# 4. score_dorks
# ---------------------------------------------------------------------------

def score_dorks(
    dorks: list[dict[str, Any]],
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Attach a "score" key to every dork dict and return the new list."""
    resolved_seed: int = seed if seed is not None else time.time_ns()
    result: list[dict[str, Any]] = []

    for index, dork in enumerate(dorks):
        # Derive a per-dork child seed that is still deterministic under a
        # master seed but unique across dorks.
        child_seed: int = resolved_seed ^ (index * 0x9E3779B9)

        scored_dork: dict[str, Any] = {
            **dork,
            "score": compute_score(
                source_score=dork.get("source_score", 0.0),
                platform=dork.get("platform", ""),
                fields_used=dork.get("fields_used", 0),
                source_mode=dork.get("mode", ""),
                seed=child_seed,
            ),
        }
        result.append(scored_dork)

    return result


# ---------------------------------------------------------------------------
# 5. select_high_value_dorks
# ---------------------------------------------------------------------------

def select_high_value_dorks(
    dorks: list[dict[str, Any]],
    threshold: float = 0.82,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Score, sort, and filter dorks to retain only high-value ones."""
    scored: list[dict[str, Any]] = score_dorks(dorks, seed=seed)

    sorted_dorks: list[dict[str, Any]] = sorted(
        scored,
        key=lambda d: d.get("score", 0.0),
        reverse=True,
    )

    return [d for d in sorted_dorks if d.get("score", 0.0) >= threshold]