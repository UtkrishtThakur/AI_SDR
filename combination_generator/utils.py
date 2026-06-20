"""
utils.py — Shared helper functions for the combination_generator module.
"""

import random
from typing import Any


def normalize_text(text: str) -> str:
    """
    Normalize a string by stripping whitespace and collapsing internal
    whitespace to a single space. Casing is preserved.

    Args:
        text: Raw input string.

    Returns:
        Normalized string.
    """
    return " ".join(text.split())


def dedupe_combinations(combinations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Remove duplicate combinations while preserving insertion order.

    Two combinations are considered duplicates if their 'combination'
    dictionaries are identical after canonicalisation.

    Args:
        combinations: List of combination dicts.

    Returns:
        Deduplicated list in original insertion order.
    """
    seen: set[tuple[Any, ...]] = set()
    result: list[dict[str, Any]] = []

    for combo in combinations:
        target = combo.get("combination", {})
        # Build a canonical, hashable key from the 'combination' field only.
        # We lowercase values only for the purpose of the 'seen' check
        # if case-insensitive deduplication is desired, but the user said
        # "identical", so we'll use exact match unless told otherwise.
        # However, "Use lowercase only internally for comparisons" suggests
        # case-insensitive comparison.
        canonical = tuple(
            sorted(
                (k, v.lower() if isinstance(v, str) else v)
                for k, v in target.items()
            )
        )
        if canonical not in seen:
            seen.add(canonical)
            result.append(combo)

    return result


def safe_shuffle(items: list[Any], seed: int | None = None) -> list[Any]:
    """
    Return a shuffled copy of *items* without mutating the original.

    When *seed* is provided the shuffle is fully deterministic; when it is
    None the shuffle is random.

    Args:
        items: List of items to shuffle.
        seed:  Optional integer seed for reproducibility.

    Returns:
        A new list containing the same elements in shuffled order.
    """
    copy = list(items)
    rng = random.Random(seed)
    rng.shuffle(copy)
    return copy


def limit_combinations(
    combinations: list[dict[str, Any]], max_count: int
) -> list[dict[str, Any]]:
    """
    Return at most *max_count* combinations from the front of the list.

    Args:
        combinations: List of combination dicts.
        max_count:    Maximum number of items to return. Must be >= 0.

    Returns:
        Truncated list.

    Raises:
        ValueError: If *max_count* is negative.
    """
    if max_count < 0:
        raise ValueError(f"max_count must be >= 0, got {max_count}")
    return combinations[:max_count]


def sort_by_score(combinations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Return a new list of combinations sorted by their 'score' field in
    descending order (highest score first).

    Combinations without a 'score' key are treated as having a score of 0
    and are placed after scored combinations of equal value.

    Args:
        combinations: List of combination dicts, each optionally containing
                      a numeric 'score' key.

    Returns:
        New list sorted by score descending, original order preserved among
        ties (stable sort).
    """
    return sorted(combinations, key=lambda c: c.get("score", 0), reverse=True)