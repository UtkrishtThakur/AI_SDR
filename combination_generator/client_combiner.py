"""
client_combiner.py — Generates diverse combinations from client-mode profile data.
"""

import itertools
import time
from typing import Any

from utils import dedupe_combinations, safe_shuffle, normalize_text


_STRENGTH_MAP: dict[str, float] = {
    "strong":  1.0,
    "medium":  0.8,
    "weak":    0.6,
    "single":  0.3,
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
    services: list[str],
    technologies: list[str],
    clients: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """service + technology + client → strength 1.0"""
    combos: list[dict[str, Any]] = []
    for service, tech, client in itertools.product(services, technologies, clients):
        combos.append(_make_combo(
            "strong", "strong",
            {"service": service, "technology": tech, "client": client},
        ))
    return safe_shuffle(combos, seed=seed)


def _medium_service_tech(
    services: list[str],
    technologies: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """service + technology → strength 0.8"""
    combos: list[dict[str, Any]] = []
    for service, tech in itertools.product(services, technologies):
        combos.append(_make_combo(
            "medium_service_tech", "medium",
            {"service": service, "technology": tech},
        ))
    return safe_shuffle(combos, seed=seed)


def _medium_service_client(
    services: list[str],
    clients: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """service + client → strength 0.8"""
    combos: list[dict[str, Any]] = []
    for service, client in itertools.product(services, clients):
        combos.append(_make_combo(
            "medium_service_client", "medium",
            {"service": service, "client": client},
        ))
    return safe_shuffle(combos, seed=seed)


def _weak_tech_client(
    technologies: list[str],
    clients: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """technology + client → strength 0.6"""
    combos: list[dict[str, Any]] = []
    for tech, client in itertools.product(technologies, clients):
        combos.append(_make_combo(
            "weak_tech_client", "weak",
            {"technology": tech, "client": client},
        ))
    return safe_shuffle(combos, seed=seed)


def _single_service(
    services: list[str],
    seed: int,
) -> list[dict[str, Any]]:
    """service only → strength 0.3"""
    combos = [
        _make_combo("single_service", "single", {"service": s})
        for s in services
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


def generate_client_combinations(
    parsed_data: dict[str, Any],
    seed: int | None = 42,
) -> list[dict[str, Any]]:
    """
    Generate diverse combinations from a client-mode profile dict.

    Reads the following keys from *parsed_data*:
        services, technologies, target_clients, ideal_clients

    target_clients and ideal_clients are merged into a single deduplicated
    client pool.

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

    services     = _normalize_field(parsed_data.get("services", []))
    technologies = _normalize_field(parsed_data.get("technologies", []))
    clients      = _normalize_field(
        parsed_data.get("target_clients", []) + parsed_data.get("ideal_clients", [])
    )

    buckets: list[list[dict[str, Any]]] = [
        _strong(services, technologies, clients, seed),
        _medium_service_tech(services, technologies, seed + 1),
        _medium_service_client(services, clients, seed + 2),
        _weak_tech_client(technologies, clients, seed + 3),
        _single_service(services, seed + 4),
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