
"""
cache_manager.py
----------------

Handles:

- cache key generation
- cache existence checks
- loading cache
- saving cache
- cleanup of stale cache files

Cache files live inside:

profile_processor/cache/

Each file:

<cache_key>.json
"""

from __future__ import annotations

import hashlib
import json
import logging

from datetime import (
    datetime,
    timedelta,
    timezone,
)

from pathlib import Path


logger = logging.getLogger(
    __name__
)


PROMPT_VERSION = "v1"

CACHE_DIR = (
    Path(__file__)
    .parent
    / "cache"
)


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def ensure_cache_dir() -> None:

    CACHE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )


def cache_path(
    cache_key: str,
) -> Path:

    return (
        CACHE_DIR
        / f"{cache_key}.json"
    )


# --------------------------------------------------
# Cache Key
# --------------------------------------------------

def generate_cache_key(
    toon_payload: str,
    mode: str,
) -> str:

    payload = (
        toon_payload
        + mode
        + PROMPT_VERSION
    )

    return hashlib.sha256(
        payload.encode(
            "utf-8"
        )
    ).hexdigest()


# --------------------------------------------------
# Exists
# --------------------------------------------------

def cache_exists(
    cache_key: str,
) -> bool:

    path = cache_path(
        cache_key
    )

    return path.is_file()


# --------------------------------------------------
# Load
# --------------------------------------------------

def load_cache(
    cache_key: str,
) -> dict:

    path = cache_path(
        cache_key
    )

    if not path.exists():

        return {}

    try:

        with open(
            path,
            "r",
            encoding="utf-8",
        ) as file:

            return json.load(
                file
            )

    except Exception as e:

        logger.warning(
            "Failed to load cache %s : %s",
            cache_key,
            e,
        )

        return {}


# --------------------------------------------------
# Save
# --------------------------------------------------

def save_cache(
    cache_key: str,
    response: dict,
    mode: str,
) -> None:

    ensure_cache_dir()

    payload = {

        "timestamp":

            datetime.now(
                tz=timezone.utc
            ).isoformat(),

        "mode":
            mode,

        "prompt_version":
            PROMPT_VERSION,

        "response":
            response,
    }

    path = cache_path(
        cache_key
    )

    try:

        with open(
            path,
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                payload,
                file,
                indent=4,
                ensure_ascii=False,
            )

    except Exception as e:

        logger.error(
            "Failed saving cache: %s",
            e,
        )


# --------------------------------------------------
# Cleanup
# --------------------------------------------------

def cleanup_old_cache(
    days: int = 30,
) -> None:

    ensure_cache_dir()

    cutoff = (

        datetime.now(
            tz=timezone.utc
        )

        - timedelta(
            days=days
        )
    )

    for file in CACHE_DIR.glob(
        "*.json"
    ):

        try:

            with open(
                file,
                "r",
                encoding="utf-8",
            ) as f:

                data = json.load(
                    f
                )

            timestamp = data.get(
                "timestamp"
            )

            if not timestamp:

                file.unlink()

                continue

            entry_time = (
                datetime.fromisoformat(
                    timestamp
                )
            )

            if entry_time < cutoff:

                file.unlink()

        except Exception:

            try:

                file.unlink()

            except Exception:

                pass

