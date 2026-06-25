# lead_gen/dork_builder.py

from __future__ import annotations

from typing import Any


DEFAULT_PLATFORM = "google"


def build_dorks_from_parsed_data(
    parsed_data: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Convert:

    {
        "dorks": [
            "...",
            "...",
            ...
        ]
    }

    into:

    [
        {
            "query": "...",
            "platform": "google"
        },
        ...
    ]
    """

    raw_dorks = parsed_data.get("dorks", [])

    if not isinstance(raw_dorks, list):
        raise ValueError("'dorks' must be a list")

    dorks: list[dict[str, Any]] = []

    seen: set[str] = set()

    for query in raw_dorks:

        query = str(query).strip()

        if not query:
            continue

        key = query.lower()

        if key in seen:
            continue

        seen.add(key)

        dorks.append(
            {
                "query": query,
                "platform": DEFAULT_PLATFORM,
            }
        )

    return dorks