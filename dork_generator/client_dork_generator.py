"""
client_dork_generator.py

High-value client dork generation.

Inputs:
- parsed_data: extracted search-intelligence fields
- config: user preferences / constraints

Goals:
- expose companies, founders, contact pages, emails, hiring, funding, pain, and communities
- favor businesses likely to buy services
- merge current schema aliases so the generator does not break across iterations
"""

from __future__ import annotations

import random
import re
from typing import Any


# ---------------------------------------------------------------------------
# Hardcoded platform and phrase scaffolding
# ---------------------------------------------------------------------------

DEFAULT_PLATFORM_TARGETS = {
    "google",
    "linkedin",
    "github",
    "wellfound",
    "ycombinator",
    "crunchbase",
    "producthunt",
    "reddit",
    "hackernews",
    "company_website",
}

COMPANY_PLATFORMS = [
    ("wellfound", "site:wellfound.com"),
    ("linkedin", "site:linkedin.com/company"),
    ("crunchbase", "site:crunchbase.com"),
    ("producthunt", "site:producthunt.com"),
    ("ycombinator", "site:ycombinator.com companies"),
]

LINKEDIN_FOUNDER_PREFIX = "site:linkedin.com/in"
LINKEDIN_COMPANY_PREFIX = "site:linkedin.com/company"
GITHUB_PREFIX = "site:github.com"
REDDIT_PREFIX = "site:reddit.com"
HN_PREFIX = "site:news.ycombinator.com"
LINKEDIN_JOBS_PREFIX = "site:linkedin.com/jobs"

CONTACT_PREFIXES = [
    "hello@",
    "info@",
    "contact@",
    "sales@",
    "support@",
    "team@",
    "mailto:",
]

COMMERCIAL_SURFACE_TERMS = [
    "book a demo",
    "request a demo",
    "contact sales",
    "talk to sales",
    "request a quote",
    "pricing",
    "partnerships",
]

DEFAULT_CONTACT_TERMS = [
    "contact",
    "contact us",
    "about us",
    "team",
    "leadership",
    "careers",
    "open positions",
]

DEFAULT_BLOG_TERMS = [
    "engineering blog",
    "architecture",
    "platform team",
    "observability",
    "tech stack",
]

DEFAULT_FUNDING_TERMS = [
    "raised funding",
    "seed funding",
    "seed round",
    "series A",
    "series B",
    "venture capital",
    "funded startup",
]

DEFAULT_HIRING_ROLES = [
    "backend engineer",
    "devops engineer",
    "ml engineer",
    "software engineer",
    "platform engineer",
    "security engineer",
    "research engineer",
]

DEFAULT_NEED_PHRASES = [
    "need help with",
    "looking for help with",
    "struggling with",
    "having issues with",
    "need support with",
]

# ---------------------------------------------------------------------------
# Core helpers
# ---------------------------------------------------------------------------

def _dork(
    query: str,
    platform: str,
    family: str,
    intent: str,
    entities: list[str],
    weight: float,
) -> dict[str, Any]:
    return {
        "query": query,
        "platform": platform,
        "query_family": family,
        "intent_type": intent,
        "expected_entities": entities,
        "weight": weight,
    }


def _as_list(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple, set)):
        return [str(v) for v in value]
    return [str(value)]


def _normalize(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text)).strip()


def _merge_terms(
    *sources: Any,
    cap: int | None = None,
    drop: set[str] | None = None,
) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    drop_set = {d.lower() for d in (drop or set())}

    for source in sources:
        for raw in _as_list(source):
            term = _normalize(raw)
            if not term:
                continue
            key = term.lower()
            if key in seen or key in drop_set:
                continue
            seen.add(key)
            out.append(term)
            if cap is not None and len(out) >= cap:
                return out

    return out


def _quote(term: str) -> str:
    t = _normalize(term)
    if not t:
        return t
    if t.startswith(("site:", "intitle:", "inurl:", "filetype:")):
        return t
    if t.startswith('"') and t.endswith('"'):
        return t
    if any(ch in t for ch in [" ", "&", "/", "-", ":", "'"]):
        return f'"{t}"'
    return t


def _apply_excludes(query: str, excludes: list[str]) -> str:
    out = query.strip()
    for term in excludes:
        t = _normalize(term)
        if not t:
            continue
        if " " in t:
            out += f' -"{t}"'
        else:
            out += f" -{t}"
    return out


def _emit(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    query: str,
    platform: str,
    family: str,
    intent: str,
    entities: list[str],
    weight: float,
    excludes: list[str],
) -> None:
    final_query = _apply_excludes(query, excludes)
    key = (platform, family, final_query.lower())
    if key in seen:
        return
    seen.add(key)
    dorks.append(
        _dork(
            query=final_query,
            platform=platform,
            family=family,
            intent=intent,
            entities=entities,
            weight=weight,
        )
    )


def _platform_enabled(targets: set[str], name: str) -> bool:
    if not targets:
        return True
    if name == "google":
        return "google" in targets or "company_website" in targets
    if name == "linkedin_jobs":
        return "linkedin" in targets or "linkedin_jobs" in targets
    return name in targets


def _company_size_terms(values: Any) -> list[str]:
    out: list[str] = []
    for raw in _as_list(values):
        t = _normalize(raw)
        if not t:
            continue
        low = t.lower()
        if "employee" in low:
            out.append(t)
        elif re.fullmatch(r"\d+\s*-\s*\d+", low):
            out.append(f"{t} employees")
        elif re.fullmatch(r"\d+\+", low):
            out.append(f"{t} employees")
        else:
            out.append(t)
    return _merge_terms(out, cap=4)


def _derive_note_terms(*texts: Any) -> list[str]:
    blob = " ".join(_normalize(t) for t in texts if t)
    low = blob.lower()

    terms: list[str] = []
    if "manual" in low or "manua" in low:
        terms.extend(["manual work", "manual processes"])
    if "mainten" in low or "maintenance" in low:
        terms.extend(["low maintenance systems", "low maintenance"])
    if "reproduc" in low:
        terms.extend(["reproducible systems", "reproducible"])
    if "hosting" in low:
        terms.extend(["hosting setup", "deployment"])
    if "end to end" in low or "end-to-end" in low:
        terms.extend(["end to end systems", "end to end"])
    return _merge_terms(terms, cap=6)


def _expand_surface_terms(terms: list[str]) -> tuple[list[str], list[str]]:
    contact: list[str] = []
    blog: list[str] = []

    for raw in terms:
        t = _normalize(raw)
        low = t.lower()
        if not t:
            continue

        # contact / people surfaces
        if "contact" in low:
            contact.extend([t, "contact", "contact us", "inurl:contact", "intitle:contact"])
        if "about" in low:
            contact.extend([t, "about", "about us", "inurl:about", "intitle:about"])
        if "team" in low:
            contact.extend([t, "team", "leadership", "inurl:team", "intitle:team"])
        if "leadership" in low:
            contact.extend([t, "leadership", "intitle:leadership"])
        if "career" in low or "job" in low or "position" in low:
            contact.extend([t, "careers", "jobs", "open positions", "inurl:careers", "intitle:jobs"])
        if "sales" in low or "partnership" in low:
            contact.extend([t, "sales", "contact sales", "talk to sales", "book a demo", "partnerships"])

        # engineering / blog surfaces
        if "blog" in low or "stack" in low or "engineering" in low:
            blog.extend([t, "engineering blog", "architecture", "platform team", "observability", "tech stack"])

    return _merge_terms(contact, cap=18), _merge_terms(blog, cap=12)


def _split_signals(terms: list[str]) -> tuple[list[str], list[str], list[str]]:
    hiring: list[str] = []
    funding: list[str] = []
    growth: list[str] = []

    for raw in terms:
        t = _normalize(raw)
        low = t.lower()
        if not t:
            continue

        if any(k in low for k in ("hiring", "open role", "open roles", "now hiring", "job opening", "job openings")):
            hiring.append(t)
        elif any(k in low for k in ("fund", "seed", "series", "raised", "venture", "investment")):
            funding.append(t)
        else:
            growth.append(t)

    return (
        _merge_terms(hiring, cap=8),
        _merge_terms(funding, cap=8),
        _merge_terms(growth, cap=8),
    )


def _derive_hiring_roles(capabilities: list[str]) -> list[str]:
    blob = " ".join(c.lower() for c in capabilities)
    roles: list[str] = []

    mapping = [
        ("backend", "backend engineer"),
        ("devops", "devops engineer"),
        ("infrastructure", "platform engineer"),
        ("platform", "platform engineer"),
        ("ml", "ml engineer"),
        ("machine learning", "ml engineer"),
        ("ai", "ai engineer"),
        ("security", "security engineer"),
        ("distributed systems", "software engineer"),
        ("automation", "automation engineer"),
        ("research", "research engineer"),
    ]

    for needle, role in mapping:
        if needle in blob:
            roles.append(role)

    roles.extend(DEFAULT_HIRING_ROLES)
    return _merge_terms(roles, cap=8)


# ---------------------------------------------------------------------------
# Dork families
# ---------------------------------------------------------------------------

def company_discovery(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    businesses: list[str],
    capabilities: list[str],
    signals: list[str],
    size_terms: list[str],
    regions: list[str],
    enabled: callable,
    excludes: list[str],
) -> None:
    # Strongest company discovery sources.
    for business in businesses:
        for platform, prefix in COMPANY_PLATFORMS:
            if not _platform_enabled(enabled.__self__ if hasattr(enabled, "__self__") else set(), platform):
                # This branch is never used; kept for type-safety friendliness.
                pass

            if not enabled(platform):
                continue

            _emit(
                dorks,
                seen,
                f'{prefix} {_quote(business)}',
                platform,
                "company_discovery",
                "company",
                ["company", "description", "website"],
                0.98,
                excludes,
            )

            for cap in capabilities[:3]:
                _emit(
                    dorks,
                    seen,
                    f'{prefix} {_quote(business)} {_quote(cap)}',
                    platform,
                    "company_discovery",
                    "company",
                    ["company", "description", "website"],
                    0.94,
                    excludes,
                )

            for sig in signals[:2]:
                _emit(
                    dorks,
                    seen,
                    f'{prefix} {_quote(business)} {_quote(sig)}',
                    platform,
                    "company_discovery",
                    "company",
                    ["company", "description", "website"],
                    0.92,
                    excludes,
                )

            for size in size_terms[:2]:
                _emit(
                    dorks,
                    seen,
                    f'{prefix} {_quote(business)} {_quote(size)}',
                    platform,
                    "company_discovery",
                    "company",
                    ["company", "description", "website"],
                    0.90,
                    excludes,
                )

        if enabled("google"):
            _emit(
                dorks,
                seen,
                f'"{business}"',
                "google",
                "company_discovery",
                "company",
                ["company", "description", "website"],
                0.95,
                excludes,
            )

            for cap in capabilities[:3]:
                _emit(
                    dorks,
                    seen,
                    f'"{business}" {_quote(cap)}',
                    "google",
                    "company_discovery",
                    "company",
                    ["company", "description", "website"],
                    0.93,
                    excludes,
                )

            for sig in signals[:3]:
                _emit(
                    dorks,
                    seen,
                    f'"{business}" {_quote(sig)}',
                    "google",
                    "company_discovery",
                    "company",
                    ["company", "description", "website"],
                    0.92,
                    excludes,
                )

            for region in regions[:2]:
                _emit(
                    dorks,
                    seen,
                    f'"{business}" {_quote(region)}',
                    "google",
                    "company_discovery",
                    "company",
                    ["company", "description", "website"],
                    0.88,
                    excludes,
                )

            for size in size_terms[:2]:
                _emit(
                    dorks,
                    seen,
                    f'"{business}" {_quote(size)}',
                    "google",
                    "company_discovery",
                    "company",
                    ["company", "description", "website"],
                    0.88,
                    excludes,
                )


def founder_discovery(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    businesses: list[str],
    people: list[str],
    regions: list[str],
    enabled: callable,
    excludes: list[str],
) -> None:
    if not (enabled("linkedin") or enabled("google") or enabled("company_website")):
        return

    for person in people:
        for business in businesses:
            if enabled("linkedin"):
                _emit(
                    dorks,
                    seen,
                    f'{LINKEDIN_FOUNDER_PREFIX} {_quote(person)} {_quote(business)}',
                    "linkedin",
                    "founder_discovery",
                    "person",
                    ["person", "role", "company", "linkedin"],
                    0.98,
                    excludes,
                )

            if enabled("google"):
                _emit(
                    dorks,
                    seen,
                    f'"{person}" "{business}"',
                    "google",
                    "founder_discovery",
                    "person",
                    ["person", "role", "company", "linkedin"],
                    0.94,
                    excludes,
                )

            for region in regions[:2]:
                if enabled("google"):
                    _emit(
                        dorks,
                        seen,
                        f'"{person}" "{business}" {_quote(region)}',
                        "google",
                        "founder_discovery",
                        "person",
                        ["person", "role", "company", "linkedin"],
                        0.90,
                        excludes,
                    )


def contact_discovery(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    businesses: list[str],
    people: list[str],
    contact_fragments: list[str],
    capabilities: list[str],
    size_terms: list[str],
    regions: list[str],
    enabled: callable,
    excludes: list[str],
) -> None:
    if not (enabled("google") or enabled("company_website")):
        return

    contact_terms = _merge_terms(contact_fragments[:12], DEFAULT_CONTACT_TERMS, cap=14)

    for business in businesses:
        for term in contact_terms[:10]:
            query_term = term if term.startswith(("inurl:", "intitle:")) else _quote(term)

            _emit(
                dorks,
                seen,
                f'"{business}" {query_term}',
                "google",
                "contact_discovery",
                "contact",
                ["company", "website", "email", "contact_page"],
                1.00,
                excludes,
            )

            if term not in ("contact", "contact us"):
                _emit(
                    dorks,
                    seen,
                    f'{query_term} "{business}"',
                    "google",
                    "contact_discovery",
                    "contact",
                    ["company", "website", "email", "contact_page"],
                    0.96,
                    excludes,
                )

        for person in people[:3]:
            for term in contact_terms[:6]:
                query_term = term if term.startswith(("inurl:", "intitle:")) else _quote(term)
                _emit(
                    dorks,
                    seen,
                    f'"{business}" "{person}" {query_term}',
                    "google",
                    "contact_discovery",
                    "contact",
                    ["company", "website", "email", "contact_page"],
                    0.95,
                    excludes,
                )

        for cap in capabilities[:2]:
            _emit(
                dorks,
                seen,
                f'"{business}" {_quote(cap)} "contact"',
                "google",
                "contact_discovery",
                "contact",
                ["company", "website", "email", "contact_page"],
                0.94,
                excludes,
            )

        for size in size_terms[:2]:
            _emit(
                dorks,
                seen,
                f'"{business}" {_quote(size)} "contact"',
                "google",
                "contact_discovery",
                "contact",
                ["company", "website", "email", "contact_page"],
                0.92,
                excludes,
            )

        for region in regions[:2]:
            _emit(
                dorks,
                seen,
                f'"{business}" "contact" {_quote(region)}',
                "google",
                "contact_discovery",
                "contact",
                ["company", "website", "email", "contact_page"],
                0.90,
                excludes,
            )


def email_discovery(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    businesses: list[str],
    people: list[str],
    contact_fragments: list[str],
    enabled: callable,
    excludes: list[str],
) -> None:
    if not (enabled("google") or enabled("company_website")):
        return

    prefixes = CONTACT_PREFIXES
    extra_hints = _merge_terms(contact_fragments[:6], ["email", "mailto"], cap=8)

    for business in businesses:
        for prefix in prefixes:
            _emit(
                dorks,
                seen,
                f'"{business}" "{prefix}"',
                "google",
                "email_discovery",
                "email",
                ["company", "email", "website"],
                1.00,
                excludes,
            )

        for hint in extra_hints[:4]:
            _emit(
                dorks,
                seen,
                f'"{business}" "{hint}"',
                "google",
                "email_discovery",
                "email",
                ["company", "email", "website"],
                0.97,
                excludes,
            )

        for person in people[:4]:
            _emit(
                dorks,
                seen,
                f'"{business}" "{person}" email',
                "google",
                "email_discovery",
                "email",
                ["company", "email", "person"],
                0.95,
                excludes,
            )


def sales_discovery(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    businesses: list[str],
    signals: list[str],
    regions: list[str],
    enabled: callable,
    excludes: list[str],
) -> None:
    if not (enabled("google") or enabled("company_website")):
        return

    for business in businesses:
        for term in COMMERCIAL_SURFACE_TERMS:
            _emit(
                dorks,
                seen,
                f'"{business}" "{term}"',
                "google",
                "sales_discovery",
                "contact",
                ["company", "website", "email", "contact_page"],
                1.00,
                excludes,
            )

        for sig in signals[:3]:
            _emit(
                dorks,
                seen,
                f'"{business}" "{sig}"',
                "google",
                "sales_discovery",
                "contact",
                ["company", "website", "email", "contact_page"],
                0.96,
                excludes,
            )

            for term in COMMERCIAL_SURFACE_TERMS[:4]:
                _emit(
                    dorks,
                    seen,
                    f'"{business}" "{sig}" "{term}"',
                    "google",
                    "sales_discovery",
                    "contact",
                    ["company", "website", "email", "contact_page"],
                    0.94,
                    excludes,
                )

        for region in regions[:2]:
            _emit(
                dorks,
                seen,
                f'"{business}" "{region}" "contact sales"',
                "google",
                "sales_discovery",
                "contact",
                ["company", "website", "email", "contact_page"],
                0.90,
                excludes,
            )


def funding_discovery(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    businesses: list[str],
    funding_terms: list[str],
    size_terms: list[str],
    regions: list[str],
    enabled: callable,
    excludes: list[str],
) -> None:
    if not (enabled("google") or enabled("crunchbase") or enabled("wellfound") or enabled("producthunt")):
        return

    funding_terms = _merge_terms(funding_terms, DEFAULT_FUNDING_TERMS, cap=10)

    for business in businesses:
        if enabled("crunchbase"):
            _emit(
                dorks,
                seen,
                f'site:crunchbase.com "{business}"',
                "crunchbase",
                "funding_discovery",
                "growth",
                ["company", "website", "funding"],
                0.98,
                excludes,
            )

        if enabled("wellfound"):
            _emit(
                dorks,
                seen,
                f'site:wellfound.com "{business}"',
                "wellfound",
                "funding_discovery",
                "growth",
                ["company", "website", "funding"],
                0.95,
                excludes,
            )

        if enabled("producthunt"):
            _emit(
                dorks,
                seen,
                f'site:producthunt.com "{business}"',
                "producthunt",
                "funding_discovery",
                "growth",
                ["company", "website", "funding"],
                0.90,
                excludes,
            )

        for term in funding_terms[:6]:
            _emit(
                dorks,
                seen,
                f'"{term}" "{business}"',
                "google",
                "funding_discovery",
                "growth",
                ["company", "website", "funding"],
                0.97,
                excludes,
            )

        for size in size_terms[:2]:
            _emit(
                dorks,
                seen,
                f'"{business}" {_quote(size)} "funding"',
                "google",
                "funding_discovery",
                "growth",
                ["company", "website", "funding"],
                0.90,
                excludes,
            )

        for region in regions[:2]:
            _emit(
                dorks,
                seen,
                f'"{business}" "{region}" "funding"',
                "google",
                "funding_discovery",
                "growth",
                ["company", "website", "funding"],
                0.88,
                excludes,
            )


def hiring_discovery(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    businesses: list[str],
    capabilities: list[str],
    signals: list[str],
    size_terms: list[str],
    regions: list[str],
    enabled: callable,
    excludes: list[str],
) -> None:
    hiring_roles = _derive_hiring_roles(capabilities)
    hiring_signals, _, _ = _split_signals(signals)
    hiring_signals = _merge_terms(hiring_signals, ["hiring", "open roles", "now hiring", "join our team"], cap=8)

    if not (enabled("google") or enabled("linkedin") or enabled("wellfound")):
        return

    for business in businesses:
        for role in hiring_roles[:6]:
            if enabled("google"):
                _emit(
                    dorks,
                    seen,
                    f'"{business}" "{role}"',
                    "google",
                    "hiring_discovery",
                    "growth",
                    ["company", "job_page", "application_link"],
                    0.98,
                    excludes,
                )

            if enabled("linkedin"):
                _emit(
                    dorks,
                    seen,
                    f'{LINKEDIN_JOBS_PREFIX} "{role}" "{business}"',
                    "linkedin",
                    "hiring_discovery",
                    "growth",
                    ["company", "job_page", "application_link"],
                    0.96,
                    excludes,
                )

            if enabled("wellfound"):
                _emit(
                    dorks,
                    seen,
                    f'site:wellfound.com "{role}" "{business}"',
                    "wellfound",
                    "hiring_discovery",
                    "growth",
                    ["company", "job_page", "application_link"],
                    0.94,
                    excludes,
                )

        for sig in hiring_signals[:4]:
            _emit(
                dorks,
                seen,
                f'"{business}" "{sig}"',
                "google",
                "hiring_discovery",
                "growth",
                ["company", "job_page", "application_link"],
                0.96,
                excludes,
            )

        for size in size_terms[:2]:
            _emit(
                dorks,
                seen,
                f'"{business}" {_quote(size)} "hiring"',
                "google",
                "hiring_discovery",
                "growth",
                ["company", "job_page", "application_link"],
                0.92,
                excludes,
            )

        for region in regions[:2]:
            _emit(
                dorks,
                seen,
                f'"{business}" "{region}" "jobs"',
                "google",
                "hiring_discovery",
                "growth",
                ["company", "job_page", "application_link"],
                0.90,
                excludes,
            )


def pain_discovery(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    businesses: list[str],
    problems: list[str],
    capabilities: list[str],
    regions: list[str],
    enabled: callable,
    excludes: list[str],
) -> None:
    need_phrases = DEFAULT_NEED_PHRASES

    if not (enabled("google") or enabled("reddit") or enabled("hackernews")):
        return

    for business in businesses:
        for problem in problems[:8]:
            if enabled("google"):
                _emit(
                    dorks,
                    seen,
                    f'"{business}" "{problem}"',
                    "google",
                    "pain_discovery",
                    "pain",
                    ["company", "person", "problem"],
                    0.94,
                    excludes,
                )

                for need in need_phrases[:3]:
                    _emit(
                        dorks,
                        seen,
                        f'"{need}" "{problem}"',
                        "google",
                        "pain_discovery",
                        "pain",
                        ["company", "person", "problem"],
                        0.92,
                        excludes,
                    )

            if enabled("reddit"):
                _emit(
                    dorks,
                    seen,
                    f'{REDDIT_PREFIX} "{problem}" "{business}"',
                    "reddit",
                    "pain_discovery",
                    "pain",
                    ["company", "person", "problem"],
                    0.90,
                    excludes,
                )

            if enabled("hackernews"):
                _emit(
                    dorks,
                    seen,
                    f'{HN_PREFIX} "{problem}" "{business}"',
                    "hackernews",
                    "pain_discovery",
                    "pain",
                    ["company", "person", "problem"],
                    0.88,
                    excludes,
                )

            for cap in capabilities[:2]:
                if enabled("google"):
                    _emit(
                        dorks,
                        seen,
                        f'"{business}" "{problem}" "{cap}"',
                        "google",
                        "pain_discovery",
                        "pain",
                        ["company", "person", "problem"],
                        0.91,
                        excludes,
                    )

        for region in regions[:2]:
            if enabled("google"):
                _emit(
                    dorks,
                    seen,
                    f'"{business}" "{region}" "{DEFAULT_NEED_PHRASES[0]}"',
                    "google",
                    "pain_discovery",
                    "pain",
                    ["company", "person", "problem"],
                    0.88,
                    excludes,
                )


def community_discovery(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    community_terms: list[str],
    enabled: callable,
    excludes: list[str],
) -> None:
    if not (enabled("github") or enabled("reddit") or enabled("hackernews")):
        return

    for term in community_terms[:10]:
        if enabled("github"):
            _emit(
                dorks,
                seen,
                f'{GITHUB_PREFIX} "{term}"',
                "github",
                "community_discovery",
                "community",
                ["organization", "person", "website"],
                0.88,
                excludes,
            )

        if enabled("reddit"):
            _emit(
                dorks,
                seen,
                f'{REDDIT_PREFIX} "{term}"',
                "reddit",
                "community_discovery",
                "community",
                ["organization", "person", "website"],
                0.86,
                excludes,
            )

        if enabled("hackernews"):
            _emit(
                dorks,
                seen,
                f'{HN_PREFIX} "{term}"',
                "hackernews",
                "community_discovery",
                "community",
                ["organization", "person", "website"],
                0.85,
                excludes,
            )


def engineering_blog_discovery(
    dorks: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    businesses: list[str],
    blog_fragments: list[str],
    capabilities: list[str],
    regions: list[str],
    enabled: callable,
    excludes: list[str],
) -> None:
    if not enabled("google"):
        return

    blog_terms = _merge_terms(blog_fragments[:10], DEFAULT_BLOG_TERMS, cap=12)

    for business in businesses:
        for term in blog_terms[:8]:
            _emit(
                dorks,
                seen,
                f'"{business}" "{term}"',
                "google",
                "engineering_blog_discovery",
                "blog",
                ["company", "website", "engineering_blog"],
                0.88,
                excludes,
            )

        for cap in capabilities[:2]:
            _emit(
                dorks,
                seen,
                f'"{business}" "{cap}" "engineering blog"',
                "google",
                "engineering_blog_discovery",
                "blog",
                ["company", "website", "engineering_blog"],
                0.87,
                excludes,
            )

        for region in regions[:2]:
            _emit(
                dorks,
                seen,
                f'"{business}" "{region}" "engineering blog"',
                "google",
                "engineering_blog_discovery",
                "blog",
                ["company", "website", "engineering_blog"],
                0.86,
                excludes,
            )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_client_dorks(
    parsed_data: dict[str, Any],
    config: dict[str, Any] | None = None,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """
    Build client-oriented dorks from parsed signals + user config.

    Accepts both current and older key names so the generator keeps working
    while the upstream schema evolves.
    """

    cfg = config or {}
    rng = random.Random(seed)

    # Normalized platform targets.
    platform_targets = _merge_terms(
        parsed_data.get("platform_targets", []),
        cfg.get("platform_targets", []),
        cap=10,
    )
    target_set = {p.lower().replace(" ", "_") for p in platform_targets}

    def enabled(name: str) -> bool:
        return _platform_enabled(target_set, name)

    # Merge aliases from current data + older data + config.
    businesses = _merge_terms(
        parsed_data.get("target_businesses", []),
        parsed_data.get("markets", []),
        parsed_data.get("businesses", []),
        cfg.get("industries", []),
        cfg.get("target_companies", []),
        cfg.get("preferred_companies", []),
        cap=8,
        drop={"mnc"},
    )

    people = _merge_terms(
        parsed_data.get("target_people", []),
        parsed_data.get("decision_makers", []),
        cfg.get("target_people", []),
        cfg.get("preferred_roles", []),
        cap=6,
    )

    capabilities = _merge_terms(
        parsed_data.get("capability_terms", []),
        parsed_data.get("services", []),
        cfg.get("services", []),
        cap=7,
    )

    problems = _merge_terms(
        parsed_data.get("problem_terms", []),
        parsed_data.get("business_problems", []),
        cap=8,
    )
    problems = _merge_terms(
        problems,
        _derive_note_terms(cfg.get("description", ""), cfg.get("notes", "")),
        cap=10,
    )

    signals = _merge_terms(
        parsed_data.get("signal_terms", []),
        parsed_data.get("growth_signals", []),
        parsed_data.get("company_signals", []),
        cap=8,
    )

    surfaces = _merge_terms(
        parsed_data.get("surface_terms", []),
        parsed_data.get("contact_keywords", []),
        cap=10,
    )
    contact_fragments, blog_fragments = _expand_surface_terms(surfaces)

    community_terms = _merge_terms(
        parsed_data.get("community_terms", []),
        parsed_data.get("technologies", []),
        cfg.get("preferred_technologies", []),
        cap=10,
    )

    size_terms = _company_size_terms(cfg.get("company_size", []))
    regions = _merge_terms(
        parsed_data.get("regions", []),
        cfg.get("locations", []),
        cap=5,
    )
    excludes = _merge_terms(
        parsed_data.get("exclude_terms", []),
        cfg.get("exclude_terms", []),
        cap=8,
    )

    # Shuffle terms so seed=None gives natural variation across runs.
    for seq in (businesses, people, capabilities, problems, signals, contact_fragments, blog_fragments, community_terms, regions, size_terms):
        rng.shuffle(seq)

    dorks: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    company_discovery(
        dorks=dorks,
        seen=seen,
        businesses=businesses,
        capabilities=capabilities,
        signals=signals,
        size_terms=size_terms,
        regions=regions,
        enabled=enabled,
        excludes=excludes,
    )

    founder_discovery(
        dorks=dorks,
        seen=seen,
        businesses=businesses,
        people=people,
        regions=regions,
        enabled=enabled,
        excludes=excludes,
    )

    contact_discovery(
        dorks=dorks,
        seen=seen,
        businesses=businesses,
        people=people,
        contact_fragments=contact_fragments,
        capabilities=capabilities,
        size_terms=size_terms,
        regions=regions,
        enabled=enabled,
        excludes=excludes,
    )

    email_discovery(
        dorks=dorks,
        seen=seen,
        businesses=businesses,
        people=people,
        contact_fragments=contact_fragments,
        enabled=enabled,
        excludes=excludes,
    )

    sales_discovery(
        dorks=dorks,
        seen=seen,
        businesses=businesses,
        signals=signals,
        regions=regions,
        enabled=enabled,
        excludes=excludes,
    )

    funding_discovery(
        dorks=dorks,
        seen=seen,
        businesses=businesses,
        funding_terms=signals,
        size_terms=size_terms,
        regions=regions,
        enabled=enabled,
        excludes=excludes,
    )

    hiring_discovery(
        dorks=dorks,
        seen=seen,
        businesses=businesses,
        capabilities=capabilities,
        signals=signals,
        size_terms=size_terms,
        regions=regions,
        enabled=enabled,
        excludes=excludes,
    )

    pain_discovery(
        dorks=dorks,
        seen=seen,
        businesses=businesses,
        problems=problems,
        capabilities=capabilities,
        regions=regions,
        enabled=enabled,
        excludes=excludes,
    )

    community_discovery(
        dorks=dorks,
        seen=seen,
        community_terms=community_terms,
        enabled=enabled,
        excludes=excludes,
    )

    engineering_blog_discovery(
        dorks=dorks,
        seen=seen,
        businesses=businesses,
        blog_fragments=blog_fragments,
        capabilities=capabilities,
        regions=regions,
        enabled=enabled,
        excludes=excludes,
    )

    return dorks