"""
internship_combiner.py — Generates diverse combinations from internship-mode profile data.
"""

import itertools
import time
from typing import Any

from utils import dedupe_combinations, safe_shuffle, normalize_text


_STRENGTH_MAP: dict[str, float] = {
    "strong": 1.0,
    "medium": 0.8,
    "weak":   0.6,
    "single": 0.3,
}


def _make_combo(
    combo_type: str,
    strength_label: str,
    fields: dict[str, str],
) -> dict[str, Any]:
    return {
        "type": combo_type,
        "strength": _STRENGTH_MAP[strength_label],
        "combination": fields,
    }


def _strong(
    roles: list[str],
    technologies: list[str],
    domains: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """role + technology + domain → strength 1.0"""
    combos: list[dict[str, Any]] = []
    for role, tech, domain in itertools.product(roles, technologies, domains):
        combos.append(_make_combo(
            "strong", "strong",
            {"role": role, "technology": tech, "domain": domain},
        ))
    return safe_shuffle(combos, seed=seed)


def _medium_role_tech(
    roles: list[str],
    technologies: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """role + technology → strength 0.8"""
    combos: list[dict[str, Any]] = []
    for role, tech in itertools.product(roles, technologies):
        combos.append(_make_combo(
            "medium_role_tech", "medium",
            {"role": role, "technology": tech},
        ))
    return safe_shuffle(combos, seed=seed)


def _medium_role_domain(
    roles: list[str],
    domains: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """role + domain → strength 0.8"""
    combos: list[dict[str, Any]] = []
    for role, domain in itertools.product(roles, domains):
        combos.append(_make_combo(
            "medium_role_domain", "medium",
            {"role": role, "domain": domain},
        ))
    return safe_shuffle(combos, seed=seed)


def _weak_tech_domain(
    technologies: list[str],
    domains: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """technology + domain → strength 0.6"""
    combos: list[dict[str, Any]] = []
    for tech, domain in itertools.product(technologies, domains):
        combos.append(_make_combo(
            "weak_tech_domain", "weak",
            {"technology": tech, "domain": domain},
        ))
    return safe_shuffle(combos, seed=seed)


def _single_role(
    roles: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """role only → strength 0.3"""
    combos = [
        _make_combo("single_role", "single", {"role": r})
        for r in roles
    ]
    return safe_shuffle(combos, seed=seed)


def _single_technology(
    technologies: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """technology only → strength 0.3"""
    combos = [
        _make_combo("single_technology", "single", {"technology": t})
        for t in technologies
    ]
    return safe_shuffle(combos, seed=seed)


def _normalize_field(values: list[str]) -> list[str]:
    """Normalize and deduplicate a list of field strings."""
    seen: set[str] = set()
    result: list[str] = []
    for v in values:
        n = normalize_text(v)
        if n and n not in seen:
            seen.add(n)
            result.append(n)
    return result


def generate_internship_combinations(
    parsed_data: dict[str, Any],
    seed: int | None = 42,
) -> list[dict[str, Any]]:
    """
    Generate diverse combinations from an internship-mode profile dict.

    Reads the following keys from *parsed_data*:
        recommended_roles, technologies, domains

    Args:
        parsed_data: Structured profile dict from the profile processor.
        seed:        Optional integer seed for deterministic shuffling.
                     If None, a seed is generated from time.time_ns().

    Returns:
        List of combination dicts, each containing:
            {
                "type":        str,
                "strength":    float,
                "combination": dict[str, str],
            }
    """
    if seed is None:
        seed = time.time_ns() % (2**32)

    roles        = _normalize_field(parsed_data.get("recommended_roles", []))
    technologies = _normalize_field(parsed_data.get("technologies", []))
    domains      = _normalize_field(parsed_data.get("domains", []))

    buckets: list[list[dict[str, Any]]] = [
        _strong(roles, technologies, domains, seed),
        _medium_role_tech(roles, technologies, seed + 1),
        _medium_role_domain(roles, domains, seed + 2),
        _weak_tech_domain(technologies, domains, seed + 3),
        _single_role(roles, seed + 4),
        _single_technology(technologies, seed + 5),
    ]

    # Interleave buckets.
    interleaved: list[dict[str, Any]] = []
    iterators = [iter(b) for b in buckets]
    active = list(range(len(iterators)))

    while active:
        exhausted = []
        for idx in active:
            item = next(iterators[idx], None)
            if item is None:
                exhausted.append(idx)
            else:
                interleaved.append(item)
        for idx in exhausted:
            active.remove(idx)

    return dedupe_combinations(interleaved)