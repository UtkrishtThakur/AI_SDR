"""
scorer.py

Scores dorks for both client and internship pipelines.

Scoring favors:
1. family quality
2. platform quality
3. intent quality
4. entity richness
5. query specificity
6. generator weight

No randomness.
"""

from __future__ import annotations

import re
from typing import Any


# ---------------------------------------------------------------------------
# Family weights
# ---------------------------------------------------------------------------

FAMILY_WEIGHTS: dict[str, float] = {
    # Client mode
    "company_discovery": 0.88,
    "founder_discovery": 0.98,
    "contact_discovery": 1.00,
    "email_discovery": 1.00,
    "sales_discovery": 0.99,
    "funding_discovery": 0.98,
    "hiring_discovery": 0.97,
    "pain_discovery": 0.98,
    "community_discovery": 0.84,
    "engineering_blog_discovery": 0.86,
    "github_discovery": 0.82,

    # Internship mode
    "ats_discovery": 1.00,
    "application_discovery": 0.99,
    "job_description_discovery": 0.98,
    "requirement_discovery": 1.00,
    "company_career_discovery": 0.97,
    "program_discovery": 0.96,
    "research_discovery": 0.98,
    "remote_discovery": 0.93,
    "paid_discovery": 0.93,
    "linkedin_job_discovery": 0.92,
    "location_discovery": 0.88,
    "startup_discovery": 0.94,
    "tech_fit_discovery": 0.95,
}

DEFAULT_FAMILY_WEIGHT: float = 0.84


# ---------------------------------------------------------------------------
# Platform weights
# ---------------------------------------------------------------------------

PLATFORM_WEIGHTS: dict[str, float] = {
    # Generic / client discovery
    "google": 0.88,
    "company_website": 0.92,
    "linkedin": 0.94,
    "linkedin_jobs": 0.95,
    "github": 0.90,
    "wellfound": 0.96,
    "ycombinator": 0.97,
    "crunchbase": 0.98,
    "producthunt": 0.91,
    "reddit": 0.88,
    "hackernews": 0.87,
    "x": 0.84,

    # Internship / ATS
    "greenhouse": 1.00,
    "lever": 1.00,
    "ashby": 1.00,
    "workday": 0.99,
    "smartrecruiters": 0.97,
}

DEFAULT_PLATFORM_WEIGHT: float = 0.80


# ---------------------------------------------------------------------------
# Intent weights
# ---------------------------------------------------------------------------

INTENT_WEIGHTS: dict[str, float] = {
    "company": 0.91,
    "person": 0.98,
    "contact": 1.00,
    "email": 1.00,
    "growth": 0.97,
    "funding": 0.98,
    "hiring": 0.98,
    "job": 1.00,
    "application": 0.99,
    "requirements": 1.00,
    "description": 0.96,
    "program": 0.96,
    "research": 0.98,
    "remote": 0.91,
    "paid": 0.94,
    "location": 0.89,
    "blog": 0.86,
    "community": 0.82,
    "pain": 0.97,
    "sales": 0.95,
    "generic": 0.80,
}

DEFAULT_INTENT_WEIGHT: float = 0.82


# ---------------------------------------------------------------------------
# Entity richness weights
# ---------------------------------------------------------------------------

ENTITY_WEIGHTS: dict[str, float] = {
    "company": 0.10,
    "description": 0.08,
    "website": 0.10,
    "person": 0.10,
    "role": 0.08,
    "linkedin": 0.06,
    "email": 0.16,
    "contact_page": 0.10,
    "title": 0.10,
    "location": 0.08,
    "requirements": 0.12,
    "application_link": 0.16,
    "job_description": 0.10,
    "salary": 0.08,
    "stipend": 0.08,
    "funding": 0.10,
    "problem": 0.08,
    "organization": 0.08,
    "engineering_blog": 0.08,
    "job_page": 0.10,
    "website_url": 0.08,
    "company_name": 0.10,
}

DEFAULT_ENTITY_WEIGHT: float = 0.0


# ---------------------------------------------------------------------------
# Global scoring weights
# ---------------------------------------------------------------------------

WEIGHT_FAMILY: float = 0.32
WEIGHT_PLATFORM: float = 0.22
WEIGHT_INTENT: float = 0.18
WEIGHT_ENTITIES: float = 0.16
WEIGHT_SPECIFICITY: float = 0.08
WEIGHT_GENERATOR: float = 0.04


# ---------------------------------------------------------------------------
# Normalization helpers
# ---------------------------------------------------------------------------

def _norm(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def _key(text: Any) -> str:
    return _norm(text).lower()


def _family_weight(family: str) -> float:
    return FAMILY_WEIGHTS.get(_key(family), DEFAULT_FAMILY_WEIGHT)


def _platform_weight(platform: str) -> float:
    return PLATFORM_WEIGHTS.get(_key(platform), DEFAULT_PLATFORM_WEIGHT)


def _intent_weight(intent: str) -> float:
    return INTENT_WEIGHTS.get(_key(intent), DEFAULT_INTENT_WEIGHT)


def entity_richness(entities: list[str]) -> float:
    """
    Higher if a dork is expected to expose more valuable entities.
    """
    if not entities:
        return 0.0

    total = 0.0
    seen: set[str] = set()

    for entity in entities:
        k = _key(entity)
        if not k or k in seen:
            continue
        seen.add(k)
        total += ENTITY_WEIGHTS.get(k, DEFAULT_ENTITY_WEIGHT)

    return min(total, 1.0)


def query_specificity_score(query: str) -> float:
    """
    Measures how search-targeted a query is.

    Very high specificity usually comes from:
    - site:
    - inurl:
    - intitle:
    - filetype:
    - quoted phrases
    """
    q = _key(query)
    score = 0.0

    operators = ("site:", "inurl:", "intitle:", "filetype:")
    op_hits = sum(1 for op in operators if op in q)
    score += min(op_hits, 4) * 0.12  # max 0.48

    quote_pairs = q.count('"') // 2
    score += min(quote_pairs, 4) * 0.06  # max 0.24

    if "@" in q or "mailto:" in q:
        score += 0.10

    # Queries with a few terms are often more useful than single-token queries.
    tokens = [
        t for t in re.split(r"\s+", q)
        if t and not t.startswith(("site:", "inurl:", "intitle:", "filetype:"))
    ]
    if 2 <= len(tokens) <= 6:
        score += 0.10
    elif len(tokens) > 6:
        score += 0.06

    return min(score, 1.0)


def compute_score(dork: dict[str, Any]) -> float:
    """
    Final score in [0, 1].
    """
    family_score = _family_weight(dork.get("query_family", ""))
    platform_score = _platform_weight(dork.get("platform", ""))
    intent_score = _intent_weight(dork.get("intent_type", ""))
    richness_score = entity_richness(dork.get("expected_entities", []))
    specificity_score = query_specificity_score(dork.get("query", ""))
    generator_weight = float(dork.get("weight", 0.8) or 0.0)

    score = (
        WEIGHT_FAMILY * family_score
        + WEIGHT_PLATFORM * platform_score
        + WEIGHT_INTENT * intent_score
        + WEIGHT_ENTITIES * richness_score
        + WEIGHT_SPECIFICITY * specificity_score
        + WEIGHT_GENERATOR * generator_weight
    )

    return round(min(max(score, 0.0), 1.0), 6)


def score_dorks(dorks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Return a new list with a score attached to each dork.
    """
    scored: list[dict[str, Any]] = []

    for dork in dorks:
        copy = dict(dork)
        copy["score"] = compute_score(copy)
        scored.append(copy)

    return scored


def sort_dorks(dorks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Sort highest-value dorks first.

    Tie-breakers are deterministic and favor:
    family quality, platform quality, intent quality,
    entity richness, specificity, and generator weight.
    """
    return sorted(
        dorks,
        key=lambda d: (
            d.get("score", 0.0),
            _family_weight(d.get("query_family", "")),
            _platform_weight(d.get("platform", "")),
            _intent_weight(d.get("intent_type", "")),
            entity_richness(d.get("expected_entities", [])),
            query_specificity_score(d.get("query", "")),
            float(d.get("weight", 0.8) or 0.0),
            _key(d.get("query", "")),
        ),
        reverse=True,
    )


def select_top_dorks(
    dorks: list[dict[str, Any]],
    limit: int = 200,
) -> list[dict[str, Any]]:
    """
    Score, sort, and keep the top-N dorks.
    """
    if limit <= 0 or not dorks:
        return []

    scored = score_dorks(dorks)
    ranked = sort_dorks(scored)
    return ranked[:limit]