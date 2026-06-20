import hashlib
import string
import time
from typing import Any

from client_templates import ALL_CLIENT_TEMPLATE_GROUPS
from randomizer import (
    random_seed,
    random_subset,
    random_field_order,
    random_template_selection,
)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Placeholder tokens that may appear inside template strings.
_PLACEHOLDER_SERVICE = "{service}"
_PLACEHOLDER_TECHNOLOGY = "{technology}"
_PLACEHOLDER_CLIENT = "{client}"

_ALL_PLACEHOLDERS: frozenset[str] = frozenset(
    {_PLACEHOLDER_SERVICE, _PLACEHOLDER_TECHNOLOGY, _PLACEHOLDER_CLIENT}
)

# How many distinct field-subset draws to make per (platform, combination).
# More draws → more dorks; keep the range tuned to hit ~15-40 total per combo.
_SUBSET_DRAWS_PER_PLATFORM = 2

# Template selection bounds per platform call.
_TEMPLATE_MIN = 2
_TEMPLATE_MAX = 5


# ---------------------------------------------------------------------------
# 0. stable_hash
# ---------------------------------------------------------------------------

def stable_hash(text: str) -> int:
    """Return a stable, reproducible integer hash for a string.

    Unlike Python's builtin hash(), this remains identical across runs.
    """
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


# ---------------------------------------------------------------------------
# 1. build_context
# ---------------------------------------------------------------------------

def build_context(combination: dict[str, Any]) -> dict[str, str]:
    """Extract and normalise the three core fields from a combination dict.

    Parameters
    ----------
    combination:
        A single entry from ``combinations.json``.  Expected shape::

            {
                "type": "strong",
                "strength": 1.0,
                "score": 0.94,
                "combination": {
                    "service": "Backend System Development",
                    "technology": "Python",
                    "client": "AI startups"
                }
            }

    Returns
    -------
    dict[str, str]
        A flat mapping with keys ``"service"``, ``"technology"``, and
        ``"client"``.  Missing keys fall back to an empty string so that
        downstream template rendering degrades gracefully rather than raising.

    Examples
    --------
    >>> combo = {"combination": {"service": "ML", "technology": "PyTorch",
    ...                          "client": "fintech"}, "score": 0.9,
    ...          "type": "strong"}
    >>> build_context(combo)
    {'service': 'ML', 'technology': 'PyTorch', 'client': 'fintech'}
    """
    inner: dict[str, str] = combination.get("combination", {})
    return {
        "service": inner.get("service", ""),
        "technology": inner.get("technology", ""),
        "client": inner.get("client", ""),
    }


# ---------------------------------------------------------------------------
# 2. count_used_fields
# ---------------------------------------------------------------------------

def count_used_fields(template: str) -> int:
    """Count how many unique combination placeholders are in the template.

    Parameters
    ----------
    template:
        The raw template string.

    Returns
    -------
    int
        Count of unique segments from {service, technology, client}.
    """
    count = 0
    for placeholder in _ALL_PLACEHOLDERS:
        if placeholder in template:
            count += 1
    return count


# ---------------------------------------------------------------------------
# 3. render_template
# ---------------------------------------------------------------------------

def render_template(
    template: str,
    fields: list[str],
    context: dict[str, str],
) -> str | None:
    """Fill a template string with values from *context* for the active *fields*.

    Only the placeholders whose keys appear in *fields* are substituted.
    Placeholders for inactive fields are left as-is first, then the function
    checks whether any unfilled placeholder tokens remain; if so it returns
    ``None`` to signal that this template is incompatible with the current
    field subset.

    Parameters
    ----------
    template:
        A raw template string such as
        ``'site:linkedin.com "{technology}" "{client}"'``.
    fields:
        The subset of field names that are active for this render, e.g.
        ``["technology", "client"]``.
    context:
        Full mapping of ``{field_name: value}`` produced by
        :func:`build_context`.

    Returns
    -------
    str | None
        The rendered query string, or ``None`` if the template requires a
        placeholder that is not present in *fields*, or if the result contains
        unresolved placeholders.

    Examples
    --------
    >>> ctx = {"service": "Backend Dev", "technology": "Python",
    ...        "client": "AI startups"}
    >>> render_template('"{technology}" "{client}"',
    ...                 ["technology", "client"], ctx)
    '"Python" "AI startups"'
    >>> render_template('"{service}" "{technology}"',
    ...                 ["client"], ctx) is None
    True
    """
    active_fields = set(fields)
    result = template

    # Substitute only the placeholders whose fields are active.
    for field, value in context.items():
        if field in active_fields and value:
            result = result.replace(f"{{{field}}}", value)

    # If any placeholder token remains (even those not in _ALL_PLACEHOLDERS),
    # or if any { } remains, the template is malformed or unsatisfied.
    if "{" in result or "}" in result:
        return None

    # Collapse any runs of whitespace left by optional tokens.
    result = " ".join(result.split())
    return result if result.strip() else None


# ---------------------------------------------------------------------------
# 4. generate_platform_dorks
# ---------------------------------------------------------------------------

def generate_platform_dorks(
    platform: str,
    templates: list[str],
    combination: dict[str, Any],
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Generate raw dork dicts for a single platform from one combination.

    Process
    -------
    1. Build the field context from *combination*.
    2. Draw several random subsets of ``[service, technology, client]``.
    3. For each subset, randomly reorder the active fields.
    4. Select a random sample of *templates* for this platform.
    5. Render each (subset × template) pair; skip incompatible renders.
    6. Return one dict per successful render.

    Parameters
    ----------
    platform:
        Platform identifier string, e.g. ``"linkedin"`` or ``"github"``.
    templates:
        Full list of template strings for this platform (from
        ``ALL_CLIENT_TEMPLATE_GROUPS``).
    combination:
        A single combination dict from ``combinations.json``.
    seed:
        Integer seed for all internal randomness.  Pass ``None`` for
        exploratory (time-based) behaviour.

    Returns
    -------
    list[dict[dict[str, Any]]]
        Each dict has the shape::

            {
                "query":        str,
                "platform":     str,
                "source_score": float,
                "fields_used":  int,
                "source_type":  str,
                "mode":         "clients",
            }
    """
    resolved_seed = random_seed(seed)
    context = build_context(combination)
    source_score: float = combination.get("score", 0.0)
    source_type: str = combination.get("type", "")

    # All candidate field names (skip empty values so we never pass blank
    # placeholders into templates).
    available_fields: list[str] = [
        field for field in ("service", "technology", "client")
        if context.get(field)
    ]

    if not available_fields:
        return []

    dorks: list[dict[str, Any]] = []

    for draw_index in range(_SUBSET_DRAWS_PER_PLATFORM):
        # Give each draw a unique but deterministic child seed.
        child_seed = resolved_seed ^ stable_hash(platform) ^ draw_index

        # --- Step 2: random subset of fields ---
        active_fields = random_subset(available_fields, seed=child_seed)

        # --- Step 3: random field order ---
        ordered_fields = random_field_order(active_fields, seed=child_seed + 1)

        # --- Step 4: random template selection ---
        selected_templates = random_template_selection(
            templates,
            min_count=_TEMPLATE_MIN,
            max_count=_TEMPLATE_MAX,
            seed=child_seed + 2,
        )

        # --- Steps 5 & 6: render and package ---
        for template in selected_templates:
            query = render_template(template, ordered_fields, context)
            if query is None:
                continue

            dorks.append(
                {
                    "query": query,
                    "platform": platform,
                    "source_score": source_score,
                    "fields_used": count_used_fields(template),
                    "source_type": source_type,
                    "mode": "clients",
                }
            )

    return dorks


# ---------------------------------------------------------------------------
# 5. generate_client_dorks
# ---------------------------------------------------------------------------

def generate_client_dorks(
    combinations: list[dict[str, Any]],
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Generate raw client-acquisition dorks for every combination.

    This is the public entry-point for the module.  It iterates over every
    combination and every platform template group, accumulating ~15-40 dork
    dicts per combination.

    Parameters
    ----------
    combinations:
        The full list of combination dicts loaded from ``combinations.json``.
    seed:
        Master integer seed.  When provided the entire generation run is
        deterministic.  Pass ``None`` for exploratory (time-based) seeding.

    Returns
    -------
    list[dict[str, Any]]
        Flat list of raw dork dicts.
    """
    resolved_seed = random_seed(seed)
    all_dorks: list[dict[str, Any]] = []

    for combo_index, combination in enumerate(combinations):
        # Unique but deterministic seed per combination.
        combo_seed = resolved_seed ^ (combo_index * 0x9E3779B9)

        for platform, templates in ALL_CLIENT_TEMPLATE_GROUPS.items():
            if not templates:
                continue

            platform_dorks = generate_platform_dorks(
                platform=platform,
                templates=templates,
                combination=combination,
                seed=combo_seed,
            )
            all_dorks.extend(platform_dorks)

    return all_dorks