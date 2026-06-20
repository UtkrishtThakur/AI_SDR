"""
dork_generator/utils.py
------------------------
Shared post-processing utilities for the dork_generator pipeline.

Pipeline position:
    scorer.py
        ↓
    utils.py   ← dedupe → sort → threshold → diversity → top-N
        ↓
    best_dorks.json

All functions are pure: they never mutate their inputs and always return new
lists.  No external dependencies; standard library only.
"""

from typing import Any


# ---------------------------------------------------------------------------
# Platform diversity caps (approximate percentage of total output allowed
# per platform).  Values are in the range (0.0, 1.0].
# ---------------------------------------------------------------------------

_PLATFORM_CAPS: dict[str, float] = {
    "linkedin":     0.30,
    "wellfound":    0.20,
    "greenhouse":   0.20,
    "lever":        0.15,
    "ashby":        0.10,
    "workday":      0.10,
    "github":       0.10,
    "reddit":       0.10,
    "x":            0.10,
    "google":       0.10,
    "contact_page": 0.10,
    "email_page":   0.10,
    "company_site": 0.10,
    # Internship-specific platforms not listed above fall back to the default.
    "linkedin_jobs":    0.30,
    "smartrecruiters":  0.10,
    "research_lab":     0.10,
}

# Platforms not found in _PLATFORM_CAPS are capped at this fraction.
_DEFAULT_CAP: float = 0.10


# ---------------------------------------------------------------------------
# 1. dedupe_dorks
# ---------------------------------------------------------------------------

def dedupe_dorks(dorks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove duplicate dorks, keeping only the first occurrence of each query-platform pair.

    Duplicate detection is based on the (query, platform) pair.
    The query is canonicalised by lowercasing and stripping whitespace.
    """
    seen: set[tuple[str, str]] = set()
    result: list[dict[str, Any]] = []

    for dork in dorks:
        query: str = dork.get("query", "").lower().strip()
        platform: str = dork.get("platform", "")
        key = (query, platform)
        if key not in seen:
            seen.add(key)
            result.append(dork)

    return result


# ---------------------------------------------------------------------------
# 2. sort_by_score
# ---------------------------------------------------------------------------

def sort_by_score(dorks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort dorks descending by ``score``, then descending by ``fields_used``.

    The sort is stable: dorks that are equal on both keys retain their
    relative order from the input list.

    Primary key   → ``score``       (higher is better)
    Secondary key → ``fields_used`` (more fields = richer query, preferred)

    Missing keys default to ``0`` / ``0`` so the function never raises on
    partial dicts.

    Parameters
    ----------
    dorks:
        List of dork dicts to sort.  The input list is never modified.

    Returns
    -------
    list[dict[str, Any]]
        A new list sorted by (score DESC, fields_used DESC).

    Examples
    --------
    >>> d = [
    ...     {"query": "a", "score": 0.5, "fields_used": 2},
    ...     {"query": "b", "score": 0.9, "fields_used": 1},
    ...     {"query": "c", "score": 0.9, "fields_used": 3},
    ... ]
    >>> [x["query"] for x in sort_by_score(d)]
    ['c', 'b', 'a']
    """
    return sorted(
        dorks,
        key=lambda d: (d.get("score", 0), d.get("fields_used", 0)),
        reverse=True,
    )


# ---------------------------------------------------------------------------
# 3. apply_threshold
# ---------------------------------------------------------------------------

def apply_threshold(
    dorks: list[dict[str, Any]],
    threshold: float,
) -> list[dict[str, Any]]:
    """Keep only dorks whose ``score`` meets or exceeds *threshold*.

    Parameters
    ----------
    dorks:
        List of dork dicts, each expected to carry a numeric ``"score"`` key.
        Dorks missing the key are treated as having a score of ``0.0`` and
        will be dropped unless *threshold* is ``0.0`` or below.
        The input list is never modified.
    threshold:
        Minimum score (inclusive) a dork must have to survive.  Typical
        values are in ``[0.0, 1.0]``, but the function imposes no such
        constraint.

    Returns
    -------
    list[dict[str, Any]]
        A new list containing only dorks with ``score >= threshold``, in
        their original relative order.

    Examples
    --------
    >>> d = [{"query": "a", "score": 0.4},
    ...      {"query": "b", "score": 0.8},
    ...      {"query": "c", "score": 0.6}]
    >>> [x["query"] for x in apply_threshold(d, 0.6)]
    ['b', 'c']
    """
    return [d for d in dorks if d.get("score", 0.0) >= threshold]


# ---------------------------------------------------------------------------
# 4. enforce_platform_diversity
# ---------------------------------------------------------------------------

def enforce_platform_diversity(
    dorks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Cap each platform's share of the output to prevent any one from dominating.

    The quota for each platform is defined in ``_PLATFORM_CAPS`` as a fraction
    of the *total* number of dorks in the input list.  Platforms not listed
    there are capped at ``_DEFAULT_CAP`` (10 %).  Caps are computed once
    against ``len(dorks)`` and rounded down to the nearest integer, with a
    minimum of 1 so that every platform can always contribute at least one
    dork if present.

    The function iterates through *dorks* in order, accepting each dork until
    its platform's quota is exhausted, then skipping subsequent dorks from
    that platform.  This preserves the ordering established by
    :func:`sort_by_score` (high-scoring dorks from each platform are accepted
    first).

    Parameters
    ----------
    dorks:
        List of dork dicts, each carrying a ``"platform"`` key.
        The input list is never modified.

    Returns
    -------
    list[dict[str, Any]]
        A new list in which no platform contributes more dorks than its
        computed quota allows.

    Examples
    --------
    >>> import math
    >>> d = [{"query": str(i), "platform": "linkedin", "score": 1.0}
    ...      for i in range(20)]
    >>> result = enforce_platform_diversity(d)
    >>> # linkedin cap = 30 % of 20 = 6
    >>> len(result)
    6
    """
    total: int = len(dorks)
    if total == 0:
        return []

    # Pre-compute integer quota for every platform that appears in *dorks*.
    platforms_seen: set[str] = {d.get("platform", "") for d in dorks}
    quotas: dict[str, int] = {
        platform: max(1, int(_PLATFORM_CAPS.get(platform, _DEFAULT_CAP) * total))
        for platform in platforms_seen
    }

    counts: dict[str, int] = {platform: 0 for platform in platforms_seen}
    result: list[dict[str, Any]] = []

    for dork in dorks:
        platform: str = dork.get("platform", "")
        if counts.get(platform, 0) < quotas.get(platform, 1):
            result.append(dork)
            counts[platform] = counts.get(platform, 0) + 1

    return result


# ---------------------------------------------------------------------------
# 5. keep_top_n
# ---------------------------------------------------------------------------

def keep_top_n(dorks: list[dict[str, Any]], n: int) -> list[dict[str, Any]]:
    """Return the first *n* items from *dorks*.

    When called after :func:`sort_by_score` this yields the *n* highest-scored
    dorks.  The input list is never modified.

    Parameters
    ----------
    dorks:
        Any list of dork dicts.
    n:
        Maximum number of items to return.  If *n* is greater than
        ``len(dorks)`` the entire list is returned.  If *n* is zero or
        negative an empty list is returned.

    Returns
    -------
    list[dict[str, Any]]
        A new list containing at most *n* elements.

    Examples
    --------
    >>> d = [{"query": "a"}, {"query": "b"}, {"query": "c"}]
    >>> keep_top_n(d, 2)
    [{'query': 'a'}, {'query': 'b'}]
    >>> keep_top_n(d, 0)
    []
    >>> d  # original unchanged
    [{'query': 'a'}, {'query': 'b'}, {'query': 'c'}]
    """
    if n <= 0:
        return []
    return list(dorks[:n])