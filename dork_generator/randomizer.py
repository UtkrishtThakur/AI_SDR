"""
dork_generator/randomizer.py
-----------------------------
Controlled randomness and exploration utilities for the dork_generator module.

All functions are pure: they never mutate their inputs and always return new
objects.  Behaviour is fully deterministic when an explicit integer seed is
supplied, and exploratory (time-based seeding) when seed=None.
"""

import random
import time
from typing import Any


# ---------------------------------------------------------------------------
# 1. random_seed
# ---------------------------------------------------------------------------

def random_seed(seed: int | None = None) -> int:
    """Return a concrete integer seed for use with the stdlib ``random`` module.

    Parameters
    ----------
    seed:
        An explicit integer seed that makes all downstream operations
        deterministic.  Pass ``None`` (the default) to derive a seed from the
        current time, which yields a different result on every call and
        therefore enables exploratory behaviour.

    Returns
    -------
    int
        The provided *seed* unchanged, or ``time.time_ns()`` when *seed* is
        ``None``.

    Examples
    --------
    >>> s = random_seed(42)
    >>> s
    42
    >>> isinstance(random_seed(), int)
    True
    """
    if seed is not None:
        return seed
    return time.time_ns()


# ---------------------------------------------------------------------------
# 2. safe_shuffle
# ---------------------------------------------------------------------------

def safe_shuffle(
    items: list[Any],
    seed: int | None = None,
) -> list[Any]:
    """Return a shuffled *copy* of *items* without mutating the original list.

    Parameters
    ----------
    items:
        Any list whose elements are to be shuffled.  The list itself is never
        modified.
    seed:
        Integer seed for the internal ``random.Random`` instance.  When
        ``None`` a time-based seed is derived via :func:`random_seed`, giving
        a different order on each call.

    Returns
    -------
    list[Any]
        A new list containing all elements of *items* in a randomised order.

    Examples
    --------
    >>> original = [1, 2, 3, 4, 5]
    >>> shuffled = safe_shuffle(original, seed=0)
    >>> original          # unchanged
    [1, 2, 3, 4, 5]
    >>> len(shuffled) == len(original)
    True
    """
    resolved_seed = random_seed(seed)
    rng = random.Random(resolved_seed)

    copy = list(items)
    rng.shuffle(copy)
    return copy


# ---------------------------------------------------------------------------
# 3. random_subset
# ---------------------------------------------------------------------------

def random_subset(
    items: list[str],
    seed: int | None = None,
) -> list[str]:
    """Return a non-empty random subset of *items*.

    Intended for selecting which combination fields (e.g. ``service``,
    ``technology``, ``client``) to include when building a dork, so that not
    every generated dork uses every available field.

    Selection strategy
    ------------------
    The function randomly picks one of three subset sizes:

    * **all fields** – the full list (reordered via :func:`safe_shuffle`)
    * **two fields** – two elements chosen without replacement
    * **one field**  – a single element

    If *items* has fewer than three elements the selection is capped to the
    actual length, so the function always returns at least one element.

    Parameters
    ----------
    items:
        A list of field values such as ``["Backend", "Python", "AI Startup"]``.
        Must contain at least one element.
    seed:
        Integer seed for reproducibility.  ``None`` triggers time-based
        exploration.

    Returns
    -------
    list[str]
        A new list with one, two, or all elements from *items*.  The original
        list is never mutated.

    Raises
    ------
    ValueError
        If *items* is empty, since returning an empty list is explicitly
        disallowed.

    Examples
    --------
    >>> fields = ["Backend", "Python", "AI Startup"]
    >>> result = random_subset(fields, seed=7)
    >>> 1 <= len(result) <= 3
    True
    >>> fields  # original unchanged
    ['Backend', 'Python', 'AI Startup']
    """
    if not items:
        raise ValueError("random_subset: 'items' must not be empty.")

    resolved_seed = random_seed(seed)
    rng = random.Random(resolved_seed)

    n = len(items)
    # Candidate sizes: all, two, one – capped to actual length.
    candidate_sizes = sorted({n, min(2, n), 1})
    chosen_size = rng.choice(candidate_sizes)

    # Sample without replacement to avoid duplicates.
    return rng.sample(items, chosen_size)


# ---------------------------------------------------------------------------
# 4. random_field_order
# ---------------------------------------------------------------------------

def random_field_order(
    fields: list[str],
    seed: int | None = None,
) -> list[str]:
    """Return a new list with the elements of *fields* in a random order.

    This allows a combination such as ``["Backend", "Python", "AI Startup"]``
    to be expressed as ``"Python Backend AI Startup"`` or
    ``"AI Startup Python Backend"``, increasing query diversity across
    generated dorks.

    Parameters
    ----------
    fields:
        The ordered list of field values to reorder.  The original list is
        never modified.
    seed:
        Integer seed for reproducibility.  ``None`` triggers time-based
        exploration.

    Returns
    -------
    list[str]
        A new list containing the same elements as *fields* in a randomly
        chosen order.

    Examples
    --------
    >>> fields = ["Backend", "Python", "AI Startup"]
    >>> reordered = random_field_order(fields, seed=3)
    >>> sorted(reordered) == sorted(fields)  # same elements, different order
    True
    >>> fields  # original unchanged
    ['Backend', 'Python', 'AI Startup']
    """
    return safe_shuffle(fields, seed=seed)


# ---------------------------------------------------------------------------
# 5. random_template_selection
# ---------------------------------------------------------------------------

def random_template_selection(
    templates: list[str],
    min_count: int = 3,
    max_count: int = 8,
    seed: int | None = None,
) -> list[str]:
    """Select a random subset of templates from a template group.

    Rather than expanding *every* template in a group (which produces
    combinatorial explosion), this function draws a manageable, randomly sized
    sample.  The result is also shuffled so that downstream consumers encounter
    templates in varying order.

    Parameters
    ----------
    templates:
        The full list of template strings available in a template group.
    min_count:
        Minimum number of templates to select.  Capped to ``len(templates)``
        if the list is shorter.  Must be ≥ 1.
    max_count:
        Maximum number of templates to select.  Capped to ``len(templates)``
        if the list is shorter.  Must be ≥ *min_count*.
    seed:
        Integer seed for reproducibility.  ``None`` triggers time-based
        exploration.

    Returns
    -------
    list[str]
        A new shuffled list containing between *min_count* and *max_count*
        elements (inclusive), never exceeding ``len(templates)``.

    Raises
    ------
    ValueError
        If *templates* is empty, or if *min_count* / *max_count* are
        logically inconsistent (min > max, or min < 1).

    Examples
    --------
    >>> tmpls = [f"template_{i}" for i in range(20)]
    >>> selected = random_template_selection(tmpls, min_count=3, max_count=8, seed=1)
    >>> 3 <= len(selected) <= 8
    True
    >>> tmpls[:3]  # original unchanged
    ['template_0', 'template_1', 'template_2']
    """
    if not templates:
        raise ValueError("random_template_selection: 'templates' must not be empty.")
    if min_count < 1:
        raise ValueError("random_template_selection: 'min_count' must be at least 1.")
    if max_count < min_count:
        raise ValueError(
            "random_template_selection: 'max_count' must be >= 'min_count'."
        )

    resolved_seed = random_seed(seed)
    rng = random.Random(resolved_seed)

    n = len(templates)
    # Clamp bounds to the actual list length so we never exceed it.
    effective_min = min(min_count, n)
    effective_max = min(max_count, n)

    chosen_count = rng.randint(effective_min, effective_max)

    # Sample without replacement, then shuffle for varied ordering.
    sampled = rng.sample(templates, chosen_count)
    rng.shuffle(sampled)
    return sampled