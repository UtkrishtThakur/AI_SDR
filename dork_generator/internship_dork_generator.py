import hashlib
import time
from typing import Any

from internship_templates import ALL_INTERNSHIP_TEMPLATE_GROUPS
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
_PLACEHOLDER_ROLE = "{role}"
_PLACEHOLDER_TECHNOLOGY = "{technology}"
_PLACEHOLDER_DOMAIN = "{domain}"

_ALL_PLACEHOLDERS: frozenset[str] = frozenset(
    {_PLACEHOLDER_ROLE, _PLACEHOLDER_TECHNOLOGY, _PLACEHOLDER_DOMAIN}
)

# Number of independent field-subset draws made per (platform, combination).
# More draws → more dorks; tuned alongside _TEMPLATE_MIN/_MAX to land in the
# 15-40 dorks-per-combination target range across ~9 platforms.
_SUBSET_DRAWS_PER_PLATFORM: int = 2

# Bounds for random_template_selection() called once per draw.
_TEMPLATE_MIN: int = 2
_TEMPLATE_MAX: int = 5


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
    """Extract and normalise the three core fields from an internship combination.

    Parameters
    ----------
    combination:
        A single entry from ``combinations.json``.  Expected shape::

            {
                "type": "strong",
                "strength": 1.0,
                "score": 0.95,
                "combination": {
                    "role":       "Backend Engineer Intern",
                    "technology": "Python",
                    "domain":     "Artificial Intelligence"
                }
            }

    Returns
    -------
    dict[str, str]
        A flat mapping with keys ``"role"``, ``"technology"``, and
        ``"domain"``.  Missing keys fall back to an empty string so that
        downstream template rendering degrades gracefully rather than raising.

    Examples
    --------
    >>> combo = {
    ...     "type": "strong", "score": 0.95,
    ...     "combination": {
    ...         "role": "ML Intern", "technology": "PyTorch",
    ...         "domain": "Computer Vision"
    ...     }
    ... }
    >>> build_context(combo)
    {'role': 'ML Intern', 'technology': 'PyTorch', 'domain': 'Computer Vision'}
    """
    inner: dict[str, str] = combination.get("combination", {})
    return {
        "role": inner.get("role", ""),
        "technology": inner.get("technology", ""),
        "domain": inner.get("domain", ""),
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
        Count of unique segments from {role, technology, domain}.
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
    If any placeholder token is left unfilled after substitution the template
    is incompatible with the current field subset and ``None`` is returned,
    allowing the caller to skip it silently.

    Parameters
    ----------
    template:
        A raw template string such as
        ``'site:boards.greenhouse.io "{role}" "{technology}"'``.
    fields:
        The subset of field names active for this render, e.g.
        ``["role", "technology"]``.
    context:
        Full mapping of ``{field_name: value}`` produced by
        :func:`build_context`.

    Returns
    -------
    str | None
        The rendered query string with all active placeholders replaced, or
        ``None`` if any placeholder remained unfilled (meaning the template
        requires a field that is not active) or if the result is empty.

    Examples
    --------
    >>> ctx = {"role": "Backend Engineer Intern", "technology": "Python",
    ...        "domain": "Artificial Intelligence"}
    >>> render_template('site:jobs.lever.co "{role}" "{technology}"',
    ...                 ["role", "technology"], ctx)
    'site:jobs.lever.co "Backend Engineer Intern" "Python"'
    >>> render_template('site:jobs.lever.co "{role}" "{domain}"',
    ...                 ["technology"], ctx) is None
    True
    """
    active_fields = set(fields)
    result = template

    # Substitute only the placeholders whose fields are active and non-empty.
    for field, value in context.items():
        if field in active_fields and value:
            result = result.replace(f"{{{field}}}", value)

    # Any remaining placeholder token means the template cannot be satisfied
    # with the current subset — discard it.
    if "{" in result or "}" in result:
        return None

    # Normalise whitespace that may have been left by optional tokens.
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
    """Generate raw dork dicts for a single job-board platform from one combination.

    Process
    -------
    1. Build the field context via :func:`build_context`.
    2. Draw ``_SUBSET_DRAWS_PER_PLATFORM`` independent random subsets of
       ``[role, technology, domain]`` using :func:`random_subset`.
    3. For each subset, randomise field order with :func:`random_field_order`.
    4. Select a random sample of *templates* via :func:`random_template_selection`.
    5. Render each (subset × template) pair; ``None`` renders are skipped.
    6. Package each successful render as a dork dict and return the list.

    Child seeds are derived deterministically from the master *seed*, the
    *platform* name, and the draw index, so two platforms never share the same
    random sequence even when given the same master seed.

    Parameters
    ----------
    platform:
        Platform identifier, e.g. ``"greenhouse"`` or ``"linkedin_jobs"``.
    templates:
        Full list of template strings for this platform (sourced from
        ``ALL_INTERNSHIP_TEMPLATE_GROUPS``).
    combination:
        A single combination dict from ``combinations.json``.
    seed:
        Integer seed for all internal randomness.  Pass ``None`` for
        exploratory (time-based) behaviour.

    Returns
    -------
    list[dict[str, Any]]
        Each dict has the shape::

            {
                "query":        str,
                "platform":     str,
                "source_score": float,
                "fields_used":  int,
                "source_type":  str,
                "mode":         "internship",
            }
    """
    resolved_seed = random_seed(seed)
    context = build_context(combination)
    source_score: float = combination.get("score", 0.0)
    source_type: str = combination.get("type", "")

    # Only include fields that carry a non-empty value.
    available_fields: list[str] = [
        field for field in ("role", "technology", "domain")
        if context.get(field)
    ]

    if not available_fields:
        return []

    dorks: list[dict[str, Any]] = []

    for draw_index in range(_SUBSET_DRAWS_PER_PLATFORM):
        # Derive a unique but deterministic child seed for this draw.
        child_seed = resolved_seed ^ stable_hash(platform) ^ draw_index

        # Step 2 – random subset of active fields.
        active_fields = random_subset(available_fields, seed=child_seed)

        # Step 3 – randomise field order within the subset.
        ordered_fields = random_field_order(active_fields, seed=child_seed + 1)

        # Step 4 – select a random sample of templates for this draw.
        selected_templates = random_template_selection(
            templates,
            min_count=_TEMPLATE_MIN,
            max_count=_TEMPLATE_MAX,
            seed=child_seed + 2,
        )

        # Steps 5 & 6 – render and package each compatible (subset, template) pair.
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
                    "mode": "internship",
                }
            )

    return dorks


# ---------------------------------------------------------------------------
# 5. generate_internship_dorks
# ---------------------------------------------------------------------------

def generate_internship_dorks(
    combinations: list[dict[str, Any]],
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Generate raw internship dorks for every combination.

    Public entry-point for this module.  Iterates over every combination and
    every platform template group, accumulating ~15-40 dork dicts per
    combination.

    Parameters
    ----------
    combinations:
        The full list of combination dicts loaded from ``combinations.json``.
    seed:
        Master integer seed.  When provided the entire run is deterministic.
        Pass ``None`` for exploratory (time-based) seeding.

    Returns
    -------
    list[dict[str, Any]]
        Flat list of raw dork dicts.
    """
    resolved_seed = random_seed(seed)
    all_dorks: list[dict[str, Any]] = []

    for combo_index, combination in enumerate(combinations):
        # Knuth multiplicative hash gives well-dispersed child seeds even for
        # consecutive combo_index values, avoiding clustering in random draws.
        combo_seed = resolved_seed ^ (combo_index * 0x9E3779B9)

        for platform, templates in ALL_INTERNSHIP_TEMPLATE_GROUPS.items():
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