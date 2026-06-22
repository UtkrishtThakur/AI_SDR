"""
randomizer.py

Post-ranking diversity utilities.

Responsibilities
----------------
- Shuffle dorks reproducibly.
- Diversify platforms.
- Diversify query families.
- Inject exploration so repeated runs with the same input do not always
  produce the same top set.
- Never modify scores.

The randomizer only changes ordering/selection, never the dork score.
"""

from __future__ import annotations

import random
import re
import time
from collections import defaultdict
from typing import Any


# ---------------------------------------------------------------------------
# Mode / family profiles
# ---------------------------------------------------------------------------

CLIENT_FAMILY_PROFILES: dict[str, dict[str, float]] = {
    "balanced": {
        "company_discovery": 1.0,
        "founder_discovery": 1.0,
        "contact_discovery": 1.0,
        "email_discovery": 1.0,
        "sales_discovery": 1.0,
        "funding_discovery": 1.0,
        "hiring_discovery": 1.0,
        "pain_discovery": 1.0,
        "community_discovery": 1.0,
        "engineering_blog_discovery": 1.0,
        "github_discovery": 1.0,
    },
    "contact": {
        "company_discovery": 0.95,
        "founder_discovery": 0.95,
        "contact_discovery": 1.60,
        "email_discovery": 1.65,
        "sales_discovery": 1.35,
        "funding_discovery": 0.90,
        "hiring_discovery": 0.85,
        "pain_discovery": 1.00,
        "community_discovery": 0.75,
        "engineering_blog_discovery": 0.85,
        "github_discovery": 0.80,
    },
    "growth": {
        "company_discovery": 1.10,
        "founder_discovery": 0.95,
        "contact_discovery": 1.00,
        "email_discovery": 0.95,
        "sales_discovery": 1.05,
        "funding_discovery": 1.55,
        "hiring_discovery": 1.45,
        "pain_discovery": 1.05,
        "community_discovery": 0.80,
        "engineering_blog_discovery": 0.90,
        "github_discovery": 0.85,
    },
    "founder": {
        "company_discovery": 1.05,
        "founder_discovery": 1.55,
        "contact_discovery": 1.15,
        "email_discovery": 1.20,
        "sales_discovery": 1.10,
        "funding_discovery": 1.15,
        "hiring_discovery": 1.00,
        "pain_discovery": 0.90,
        "community_discovery": 0.75,
        "engineering_blog_discovery": 0.85,
        "github_discovery": 0.80,
    },
    "community": {
        "company_discovery": 0.90,
        "founder_discovery": 0.85,
        "contact_discovery": 0.85,
        "email_discovery": 0.85,
        "sales_discovery": 0.80,
        "funding_discovery": 0.80,
        "hiring_discovery": 0.85,
        "pain_discovery": 1.00,
        "community_discovery": 1.60,
        "engineering_blog_discovery": 1.15,
        "github_discovery": 1.45,
    },
    "sales": {
        "company_discovery": 1.05,
        "founder_discovery": 0.95,
        "contact_discovery": 1.45,
        "email_discovery": 1.50,
        "sales_discovery": 1.65,
        "funding_discovery": 0.95,
        "hiring_discovery": 0.90,
        "pain_discovery": 1.10,
        "community_discovery": 0.80,
        "engineering_blog_discovery": 0.85,
        "github_discovery": 0.80,
    },
}

INTERNSHIP_FAMILY_PROFILES: dict[str, dict[str, float]] = {
    "balanced": {
        "ats_discovery": 1.0,
        "application_discovery": 1.0,
        "job_description_discovery": 1.0,
        "requirement_discovery": 1.0,
        "company_career_discovery": 1.0,
        "program_discovery": 1.0,
        "research_discovery": 1.0,
        "remote_discovery": 1.0,
        "paid_discovery": 1.0,
        "linkedin_job_discovery": 1.0,
        "location_discovery": 1.0,
        "startup_discovery": 1.0,
        "tech_fit_discovery": 1.0,
    },
    "ats": {
        "ats_discovery": 1.65,
        "application_discovery": 1.45,
        "job_description_discovery": 1.25,
        "requirement_discovery": 1.35,
        "company_career_discovery": 1.25,
        "program_discovery": 0.95,
        "research_discovery": 0.95,
        "remote_discovery": 0.90,
        "paid_discovery": 0.85,
        "linkedin_job_discovery": 1.15,
        "location_discovery": 0.95,
        "startup_discovery": 1.00,
        "tech_fit_discovery": 1.05,
    },
    "research": {
        "ats_discovery": 0.95,
        "application_discovery": 1.00,
        "job_description_discovery": 1.05,
        "requirement_discovery": 1.20,
        "company_career_discovery": 0.95,
        "program_discovery": 1.10,
        "research_discovery": 1.75,
        "remote_discovery": 0.90,
        "paid_discovery": 0.85,
        "linkedin_job_discovery": 0.90,
        "location_discovery": 0.85,
        "startup_discovery": 0.90,
        "tech_fit_discovery": 1.15,
    },
    "startup": {
        "ats_discovery": 1.15,
        "application_discovery": 1.15,
        "job_description_discovery": 1.00,
        "requirement_discovery": 1.00,
        "company_career_discovery": 1.20,
        "program_discovery": 1.05,
        "research_discovery": 0.95,
        "remote_discovery": 1.00,
        "paid_discovery": 0.90,
        "linkedin_job_discovery": 1.00,
        "location_discovery": 0.90,
        "startup_discovery": 1.65,
        "tech_fit_discovery": 1.10,
    },
    "remote": {
        "ats_discovery": 1.00,
        "application_discovery": 1.05,
        "job_description_discovery": 1.00,
        "requirement_discovery": 1.00,
        "company_career_discovery": 0.95,
        "program_discovery": 1.00,
        "research_discovery": 0.95,
        "remote_discovery": 1.75,
        "paid_discovery": 0.95,
        "linkedin_job_discovery": 1.05,
        "location_discovery": 1.20,
        "startup_discovery": 1.00,
        "tech_fit_discovery": 1.05,
    },
    "paid": {
        "ats_discovery": 0.95,
        "application_discovery": 1.00,
        "job_description_discovery": 0.95,
        "requirement_discovery": 0.95,
        "company_career_discovery": 0.95,
        "program_discovery": 1.00,
        "research_discovery": 0.95,
        "remote_discovery": 0.90,
        "paid_discovery": 1.75,
        "linkedin_job_discovery": 0.95,
        "location_discovery": 0.90,
        "startup_discovery": 0.95,
        "tech_fit_discovery": 1.00,
    },
    "tech_fit": {
        "ats_discovery": 0.95,
        "application_discovery": 1.00,
        "job_description_discovery": 1.10,
        "requirement_discovery": 1.30,
        "company_career_discovery": 0.95,
        "program_discovery": 1.00,
        "research_discovery": 1.00,
        "remote_discovery": 0.95,
        "paid_discovery": 0.90,
        "linkedin_job_discovery": 0.95,
        "location_discovery": 0.90,
        "startup_discovery": 0.95,
        "tech_fit_discovery": 1.65,
    },
}

CLIENT_PLATFORM_PROFILES: dict[str, dict[str, float]] = {
    "balanced": {
        "google": 1.0,
        "linkedin": 1.0,
        "github": 1.0,
        "wellfound": 1.0,
        "ycombinator": 1.0,
        "crunchbase": 1.0,
        "producthunt": 1.0,
        "reddit": 1.0,
        "hackernews": 1.0,
        "company_website": 1.0,
        "x": 1.0,
    },
    "discovery": {
        "google": 1.25,
        "linkedin": 1.10,
        "github": 0.95,
        "wellfound": 1.20,
        "ycombinator": 1.15,
        "crunchbase": 1.20,
        "producthunt": 1.05,
        "reddit": 0.90,
        "hackernews": 0.90,
        "company_website": 1.20,
        "x": 0.95,
    },
    "social": {
        "google": 0.95,
        "linkedin": 1.35,
        "github": 0.90,
        "wellfound": 1.00,
        "ycombinator": 0.95,
        "crunchbase": 1.00,
        "producthunt": 0.95,
        "reddit": 1.10,
        "hackernews": 1.00,
        "company_website": 1.05,
        "x": 1.20,
    },
    "startup": {
        "google": 1.00,
        "linkedin": 1.00,
        "github": 0.90,
        "wellfound": 1.40,
        "ycombinator": 1.35,
        "crunchbase": 1.20,
        "producthunt": 1.20,
        "reddit": 0.90,
        "hackernews": 1.00,
        "company_website": 1.05,
        "x": 0.95,
    },
    "community": {
        "google": 0.90,
        "linkedin": 0.85,
        "github": 1.35,
        "wellfound": 0.90,
        "ycombinator": 0.95,
        "crunchbase": 0.90,
        "producthunt": 0.95,
        "reddit": 1.40,
        "hackernews": 1.35,
        "company_website": 0.95,
        "x": 0.90,
    },
    "company_site": {
        "google": 1.20,
        "linkedin": 1.05,
        "github": 0.85,
        "wellfound": 1.00,
        "ycombinator": 0.95,
        "crunchbase": 1.00,
        "producthunt": 0.95,
        "reddit": 0.85,
        "hackernews": 0.85,
        "company_website": 1.45,
        "x": 0.85,
    },
}

INTERNSHIP_PLATFORM_PROFILES: dict[str, dict[str, float]] = {
    "balanced": {
        "google": 1.0,
        "linkedin": 1.0,
        "linkedin_jobs": 1.0,
        "github": 1.0,
        "wellfound": 1.0,
        "greenhouse": 1.0,
        "lever": 1.0,
        "ashby": 1.0,
        "workday": 1.0,
        "smartrecruiters": 1.0,
        "company_website": 1.0,
    },
    "ats": {
        "google": 1.05,
        "linkedin": 0.95,
        "linkedin_jobs": 1.25,
        "github": 0.85,
        "wellfound": 1.00,
        "greenhouse": 1.45,
        "lever": 1.45,
        "ashby": 1.35,
        "workday": 1.30,
        "smartrecruiters": 1.20,
        "company_website": 1.10,
    },
    "research": {
        "google": 1.15,
        "linkedin": 0.95,
        "linkedin_jobs": 0.90,
        "github": 1.10,
        "wellfound": 0.90,
        "greenhouse": 0.95,
        "lever": 0.95,
        "ashby": 0.95,
        "workday": 0.90,
        "smartrecruiters": 0.90,
        "company_website": 1.05,
    },
    "startup": {
        "google": 1.00,
        "linkedin": 1.00,
        "linkedin_jobs": 0.95,
        "github": 0.90,
        "wellfound": 1.45,
        "greenhouse": 1.15,
        "lever": 1.15,
        "ashby": 1.10,
        "workday": 1.00,
        "smartrecruiters": 1.00,
        "company_website": 1.10,
    },
    "remote": {
        "google": 1.15,
        "linkedin": 0.95,
        "linkedin_jobs": 1.10,
        "github": 0.95,
        "wellfound": 1.00,
        "greenhouse": 1.00,
        "lever": 1.00,
        "ashby": 1.00,
        "workday": 1.00,
        "smartrecruiters": 0.95,
        "company_website": 1.10,
    },
    "linkedin": {
        "google": 0.95,
        "linkedin": 1.40,
        "linkedin_jobs": 1.45,
        "github": 0.85,
        "wellfound": 1.00,
        "greenhouse": 1.00,
        "lever": 0.95,
        "ashby": 0.95,
        "workday": 0.95,
        "smartrecruiters": 0.95,
        "company_website": 1.00,
    },
    "company_site": {
        "google": 1.15,
        "linkedin": 0.95,
        "linkedin_jobs": 0.95,
        "github": 0.85,
        "wellfound": 0.95,
        "greenhouse": 1.10,
        "lever": 1.10,
        "ashby": 1.05,
        "workday": 1.05,
        "smartrecruiters": 1.05,
        "company_website": 1.40,
    },
}


# ---------------------------------------------------------------------------
# Fixed limits / defaults
# ---------------------------------------------------------------------------

DEFAULT_PLATFORM_LIMITS = {
    # clients
    "wellfound": 0.20,
    "linkedin": 0.15,
    "github": 0.15,
    "reddit": 0.15,
    "ycombinator": 0.10,
    "crunchbase": 0.10,
    "producthunt": 0.10,
    "x": 0.10,
    "company_website": 0.15,
    "hackernews": 0.10,

    # internships
    "greenhouse": 0.25,
    "lever": 0.20,
    "ashby": 0.15,
    "workday": 0.15,
    "smartrecruiters": 0.10,
    "linkedin_jobs": 0.10,

    # fallback
    "google": 0.20,
}


def _rng(seed: int | None = None) -> random.Random:
    return random.Random(time.time_ns() if seed is None else seed)


def _norm(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def _key(text: Any) -> str:
    return _norm(text).lower()


def _mode_from_families(dorks: list[dict[str, Any]]) -> str:
    internship_markers = {
        "ats_discovery",
        "application_discovery",
        "job_description_discovery",
        "requirement_discovery",
        "company_career_discovery",
        "program_discovery",
        "research_discovery",
        "remote_discovery",
        "paid_discovery",
        "linkedin_job_discovery",
        "location_discovery",
        "startup_discovery",
        "tech_fit_discovery",
    }
    client_markers = {
        "company_discovery",
        "founder_discovery",
        "contact_discovery",
        "email_discovery",
        "sales_discovery",
        "funding_discovery",
        "hiring_discovery",
        "pain_discovery",
        "community_discovery",
        "engineering_blog_discovery",
        "github_discovery",
    }

    i = 0
    c = 0
    for d in dorks:
        fam = _key(d.get("query_family", ""))
        if fam in internship_markers:
            i += 1
        elif fam in client_markers:
            c += 1
    return "internship" if i > c else "clients"


def _choose_profile(profiles: dict[str, dict[str, float]], rng: random.Random, forced: str | None = None) -> tuple[str, dict[str, float]]:
    if forced and forced in profiles:
        return forced, profiles[forced]
    name = rng.choice(list(profiles))
    return name, profiles[name]


def _adjust_weights(
    present_keys: set[str],
    base: dict[str, float],
    fallback: float = 1.0,
) -> dict[str, float]:
    out = {k: base.get(k, fallback) for k in present_keys}
    return {k: v for k, v in out.items() if v > 0}


def _weighted_allocation(weights: dict[str, float], total: int) -> dict[str, int]:
    """
    Integer allocation that sums to total and tries to preserve relative weights.
    Each positive bucket gets at least one item if total allows.
    """
    if total <= 0 or not weights:
        return {}

    items = [(k, max(0.0, float(v))) for k, v in weights.items() if v > 0]
    if not items:
        return {}

    items.sort(key=lambda kv: (kv[1], kv[0]), reverse=True)
    keys = [k for k, _ in items]
    vals = [v for _, v in items]
    n = len(keys)

    if total <= n:
        # Give one to the strongest buckets.
        alloc = {k: 0 for k in keys}
        for k in keys[:total]:
            alloc[k] = 1
        return alloc

    # Start with one per bucket, then distribute remaining by largest remainder.
    alloc = {k: 1 for k in keys}
    remaining = total - n
    s = sum(vals) or float(n)

    raw = {k: total * (v / s) for k, v in items}
    # Subtract the mandatory ones already allocated.
    remainder_scores = {k: raw[k] - 1.0 for k in keys}

    whole_extra = {k: int(max(0.0, remainder_scores[k])) for k in keys}
    used = sum(whole_extra.values())
    for k, add in whole_extra.items():
        alloc[k] += add

    remaining -= used
    if remaining <= 0:
        return alloc

    # Largest fractional remainder gets the rest.
    frac_order = sorted(
        keys,
        key=lambda k: (remainder_scores[k] - int(max(0.0, remainder_scores[k])), weights[k], k),
        reverse=True,
    )
    idx = 0
    while remaining > 0 and frac_order:
        alloc[frac_order[idx % len(frac_order)]] += 1
        remaining -= 1
        idx += 1

    return alloc


def _bucket_equal_scores(dorks: list[dict[str, Any]], rng: random.Random) -> list[dict[str, Any]]:
    buckets: dict[float, list[dict[str, Any]]] = defaultdict(list)
    for d in dorks:
        score = round(float(d.get("score", 0.0)), 6)
        buckets[score].append(d)

    out: list[dict[str, Any]] = []
    for score in sorted(buckets, reverse=True):
        group = buckets[score]
        rng.shuffle(group)
        out.extend(group)
    return out


def _priority(dork: dict[str, Any], fam_w: dict[str, float], plat_w: dict[str, float], rng: random.Random) -> float:
    """
    Higher priority = more likely to survive diversity filtering.

    Base score still dominates, but family/platform profiles and a tiny jitter
    shift which high-quality dorks make the cut on any given run.
    """
    score = float(dork.get("score", 0.0))
    fam = _key(dork.get("query_family", ""))
    plat = _key(dork.get("platform", ""))

    family_bonus = (fam_w.get(fam, 1.0) - 1.0) * 40.0
    platform_bonus = (plat_w.get(plat, 1.0) - 1.0) * 28.0
    jitter = rng.random() * 4.0

    # Preserve score ordering mostly, but allow diversity profiles to move
    # similarly-scored items around.
    return (score * 1000.0) + family_bonus + platform_bonus + jitter


def _greedy_select(
    ranked: list[dict[str, Any]],
    limit: int,
    family_quota: dict[str, int],
    platform_quota: dict[str, int],
    family_soft: bool = True,
    platform_soft: bool = True,
) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    fam_counts: dict[str, int] = defaultdict(int)
    plat_counts: dict[str, int] = defaultdict(int)

    for d in ranked:
        if len(selected) >= limit:
            break

        fam = _key(d.get("query_family", ""))
        plat = _key(d.get("platform", ""))

        fam_limit = family_quota.get(fam, limit)
        plat_limit = platform_quota.get(plat, limit)

        fam_ok = fam_counts[fam] < fam_limit
        plat_ok = plat_counts[plat] < plat_limit

        if fam_ok and plat_ok:
            selected.append(d)
            fam_counts[fam] += 1
            plat_counts[plat] += 1
            continue

        if family_soft and plat_ok:
            # Allow family overage if the platform is still healthy.
            selected.append(d)
            fam_counts[fam] += 1
            plat_counts[plat] += 1
            continue

        if platform_soft and fam_ok:
            # Allow platform overage if the family still needs representation.
            selected.append(d)
            fam_counts[fam] += 1
            plat_counts[plat] += 1
            continue

    return selected


def _fill_remaining(
    pool: list[dict[str, Any]],
    already: set[tuple[str, str, str]],
    selected: list[dict[str, Any]],
    limit: int,
    platform_quota: dict[str, int],
) -> None:
    plat_counts: dict[str, int] = defaultdict(int)
    for d in selected:
        plat_counts[_key(d.get("platform", ""))] += 1

    for d in pool:
        if len(selected) >= limit:
            break

        key = (_key(d.get("platform", "")), _key(d.get("query_family", "")), _key(d.get("query", "")))
        if key in already:
            continue

        plat = _key(d.get("platform", ""))
        if plat_counts[plat] < platform_quota.get(plat, limit):
            selected.append(d)
            already.add(key)
            plat_counts[plat] += 1


def diversify_dorks(
    dorks: list[dict[str, Any]],
    limit: int = 200,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """
    Final post-ranking diversity pipeline.

    What it does:
    - shuffles equal-score buckets
    - picks a random family profile
    - picks a random platform profile
    - ranks by score + profile bias + tiny jitter
    - selects with family/platform quotas
    - injects exploration so repeated runs differ
    """
    if limit <= 0 or not dorks:
        return []

    rng = _rng(seed)
    mode = _mode_from_families(dorks)

    # Clean up equal-score ties first.
    dorks = _bucket_equal_scores(dorks, rng)

    families_present = {_key(d.get("query_family", "")) for d in dorks if d.get("query_family")}
    platforms_present = {_key(d.get("platform", "")) for d in dorks if d.get("platform")}

    if mode == "internship":
        family_profile_name, family_profile = _choose_profile(INTERNSHIP_FAMILY_PROFILES, rng)
        platform_profile_name, platform_profile = _choose_profile(INTERNSHIP_PLATFORM_PROFILES, rng)
    else:
        family_profile_name, family_profile = _choose_profile(CLIENT_FAMILY_PROFILES, rng)
        platform_profile_name, platform_profile = _choose_profile(CLIENT_PLATFORM_PROFILES, rng)

    # Keep only weights for present keys so quotas are meaningful.
    family_weights = _adjust_weights(families_present, family_profile, fallback=1.0)
    platform_weights = _adjust_weights(platforms_present, platform_profile, fallback=1.0)

    family_quota = _weighted_allocation(family_weights, limit)
    platform_quota = _weighted_allocation(platform_weights, limit)

    # Rank by score, then by the chosen diversity profile.
    ranked = sorted(
        dorks,
        key=lambda d: (
            _priority(d, family_weights, platform_weights, rng),
            _key(d.get("query", "")),
        ),
        reverse=True,
    )

    # Exploration budget: a small slice of the final result comes from lower
    # ranked items so repeated runs with identical inputs still vary.
    explore_rate = rng.uniform(0.10, 0.18)
    explore_n = max(8, int(limit * explore_rate))
    main_n = max(0, limit - explore_n)

    # Use a larger top pool than the final limit so the selection can vary.
    pool_cut = min(len(ranked), max(limit * 4, limit + 60))
    top_pool = ranked[:pool_cut]
    exploration_pool = ranked[pool_cut:]

    already: set[tuple[str, str, str]] = set()

    # Pass 1: fill most of the quota from the top-ranked pool using soft family/platform constraints.
    selected = _greedy_select(
        top_pool,
        limit=main_n,
        family_quota=family_quota,
        platform_quota=platform_quota,
        family_soft=True,
        platform_soft=True,
    )

    for d in selected:
        already.add((_key(d.get("platform", "")), _key(d.get("query_family", "")), _key(d.get("query", ""))))

    # Pass 2: exploration injection from lower-ranked pool.
    # Prefer dorks from underrepresented families/platforms, but don't enforce
    # family caps too hard here.
    rng.shuffle(exploration_pool)
    exploration_pool = sorted(
        exploration_pool,
        key=lambda d: (
            _priority(d, family_weights, platform_weights, rng) * 0.85,
            _key(d.get("query", "")),
        ),
        reverse=True,
    )

    _fill_remaining(
        pool=exploration_pool,
        already=already,
        selected=selected,
        limit=limit,
        platform_quota=platform_quota,
    )

    # Pass 3: if still short, fill from the remainder of the ranked pool.
    if len(selected) < limit:
        rest = [d for d in ranked if (_key(d.get("platform", "")), _key(d.get("query_family", "")), _key(d.get("query", ""))) not in already]
        rng.shuffle(rest)
        rest = sorted(
            rest,
            key=lambda d: (
                _priority(d, family_weights, platform_weights, rng) * 0.90,
                _key(d.get("query", "")),
            ),
            reverse=True,
        )
        _fill_remaining(
            pool=rest,
            already=already,
            selected=selected,
            limit=limit,
            platform_quota={**platform_quota},
        )

    # Final fallback: if anything still missing, append the absolute best remaining
    # dorks regardless of quotas.
    if len(selected) < limit:
        for d in ranked:
            if len(selected) >= limit:
                break
            key = (_key(d.get("platform", "")), _key(d.get("query_family", "")), _key(d.get("query", "")))
            if key in already:
                continue
            selected.append(d)
            already.add(key)

    return selected[:limit]