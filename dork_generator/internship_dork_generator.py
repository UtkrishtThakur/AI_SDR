"""
internship_dork_generator.py

Entity-first internship dork generation.

Inputs:
- parsed_data: Gemini output (role_terms, track_terms, technology_terms, requirement_terms,
  company_terms, program_terms, research_terms, surface_terms, salary_terms, regions, exclude_terms)
- config: user preferences (preferred_roles, domains, preferred_companies, preferred_technologies,
  locations, internship_type, experience_level, notes)

Output:
- list of dork dicts with:
  query, platform, query_family, intent_type, expected_entities, weight
"""

from __future__ import annotations

import re
from typing import Any


ATS_PLATFORMS: list[tuple[str, str]] = [
    ("greenhouse", "boards.greenhouse.io"),
    ("lever", "jobs.lever.co"),
    ("ashby", "jobs.ashbyhq.com"),
    ("workday", "myworkdayjobs.com"),
    ("smartrecruiters", "jobs.smartrecruiters.com"),
]

STARTUP_PLATFORMS: list[tuple[str, str]] = [
    ("wellfound", "site:wellfound.com"),
    ("linkedin_jobs", "site:linkedin.com/jobs"),
]

APPLICATION_SURFACES = ["apply", "apply now", "jobs", "careers", "open positions"]
DESCRIPTION_SURFACES = [
    "job description",
    "responsibilities",
    "qualifications",
    "what you'll do",
    "who you are",
    "about the role",
]
REMOTE_TERMS = ["remote", "work from home", "virtual", "anywhere"]
PAID_TERMS = ["stipend", "paid internship", "salary"]
GITHUB_BASE_TERMS = ["site:github.com"]

GENERIC_COMPANY_TERMS = {"mnc", "m.n.c.", "multinational company"}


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
    return [str(v) for v in value]


def _normalize(term: Any) -> str:
    s = re.sub(r"\s+", " ", str(term)).strip()
    return s


def _merge_terms(*groups: Any, cap: int | None = None, drop: set[str] | None = None) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    drop_set = {d.lower() for d in (drop or set())}

    for group in groups:
        for raw in _as_list(group):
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
    t = term.strip()
    if not t:
        return t
    if t.startswith(("site:", "intitle:", "inurl:", "filetype:")):
        return t
    if t.startswith('"') and t.endswith('"'):
        return t
    if any(ch in t for ch in [" ", "&", "/", "-", "'"]):
        return f'"{t}"'
    return t


def _apply_excludes(query: str, excludes: list[str]) -> str:
    q = query.strip()
    for term in excludes:
        t = _normalize(term)
        if not t:
            continue
        if " " in t:
            q += f' -"{t}"'
        else:
            q += f" -{t}"
    return q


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


def _config_program_terms(config: dict[str, Any]) -> list[str]:
    terms: list[str] = []

    internship_type = _normalize(config.get("internship_type", "")).lower()
    experience_level = _normalize(config.get("experience_level", "")).lower()
    notes = _normalize(config.get("notes", "")).lower()

    if "full" in internship_type:
        terms.append("full-time internship")

    if "student" in experience_level:
        terms.extend([
            "student program",
            "university hiring",
            "early careers",
            "new grad",
        ])

    if "research" in notes:
        terms.extend([
            "research internship",
            "research program",
        ])

    return terms


def generate_internship_dorks(
    parsed_data: dict[str, Any],
    config: dict[str, Any] | None = None,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """
    Build high-value internship dorks from Gemini output + config.

    This version is entity-first:
    - application links
    - job descriptions
    - requirements / qualifications
    - company careers pages
    - research internships
    - paid / stipend exposure
    - remote exposure
    - ATS / platform discovery
    """

    cfg = config or {}

    # Strong, searchable role/title material.
    preferred_roles = _merge_terms(cfg.get("preferred_roles", []), cap=6)
    role_terms = _merge_terms(preferred_roles, parsed_data.get("role_terms", []), cap=7)

    # Broad skill/track material.
    track_terms = _merge_terms(
        parsed_data.get("track_terms", []),
        cfg.get("domains", []),
        cap=7,
    )

    # Specific technologies and stack words.
    technology_terms = _merge_terms(
        cfg.get("preferred_technologies", []),
        parsed_data.get("technology_terms", []),
        cap=12,
    )

    # Requirements / qualifications / description vocabulary.
    requirement_terms = _merge_terms(
        parsed_data.get("requirement_terms", []),
        DESCRIPTION_SURFACES,
        cap=10,
    )

    # Preferred companies / MNC targets.
    company_terms = _merge_terms(
        cfg.get("preferred_companies", []),
        parsed_data.get("company_terms", []),
        cap=6,
        drop=GENERIC_COMPANY_TERMS,
    )

    # Program language: internship, student programs, early careers, etc.
    program_terms = _merge_terms(
        parsed_data.get("program_terms", []),
        _config_program_terms(cfg),
        cap=8,
    )

    # Research-specific language.
    research_terms = _merge_terms(
        parsed_data.get("research_terms", []),
        cap=8,
    )

    # Surface words for apply/careers/jobs/open positions.
    surface_terms = _merge_terms(
        parsed_data.get("surface_terms", []),
        APPLICATION_SURFACES,
        cap=8,
    )

    salary_terms = _merge_terms(
        parsed_data.get("salary_terms", []),
        PAID_TERMS,
        cap=4,
    )

    regions = _merge_terms(
        cfg.get("locations", []),
        parsed_data.get("regions", []),
        cap=5,
    )

    excludes = _merge_terms(
        parsed_data.get("exclude_terms", []),
        cfg.get("exclude_terms", []),
        cap=8,
    )

    remote_requested = any("remote" in r.lower() for r in regions)

    # If Gemini gave only generic role tokens, fall back to tracks.
    core_titles = role_terms or track_terms

    dorks: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    # 1) ATS discovery: strongest source for title/company/location/app link.
    for title in core_titles:
        preferred_boost = 1.0 if title in preferred_roles else 0.95
        for platform, domain in ATS_PLATFORMS:
            _emit(
                dorks,
                seen,
                query=f'site:{domain} {_quote(title)}',
                platform=platform,
                family="ats_discovery",
                intent="job",
                entities=[
                    "title",
                    "company",
                    "location",
                    "requirements",
                    "application_link",
                ],
                weight=preferred_boost,
                excludes=excludes,
            )

    # 2) Application discovery: expose apply pages and open positions.
    for title in core_titles:
        for surface in surface_terms:
            _emit(
                dorks,
                seen,
                query=f'{_quote(title)} {_quote(surface)}',
                platform="google",
                family="application_discovery",
                intent="application",
                entities=[
                    "title",
                    "company",
                    "application_link",
                    "location",
                ],
                weight=0.94,
                excludes=excludes,
            )

        _emit(
            dorks,
            seen,
            query=f'intitle:careers {_quote(title)}',
            platform="google",
            family="application_discovery",
            intent="application",
            entities=[
                "title",
                "company",
                "application_link",
                "location",
            ],
            weight=0.95,
            excludes=excludes,
        )

        _emit(
            dorks,
            seen,
            query=f'inurl:apply {_quote(title)}',
            platform="google",
            family="application_discovery",
            intent="application",
            entities=[
                "title",
                "company",
                "application_link",
                "location",
            ],
            weight=0.95,
            excludes=excludes,
        )

    # 3) Job description discovery: good for responsibilities / day-to-day info.
    for title in core_titles:
        for term in DESCRIPTION_SURFACES:
            _emit(
                dorks,
                seen,
                query=f'{_quote(title)} {_quote(term)}',
                platform="google",
                family="job_description_discovery",
                intent="description",
                entities=[
                    "title",
                    "company",
                    "job_description",
                    "requirements",
                ],
                weight=0.96,
                excludes=excludes,
            )

            _emit(
                dorks,
                seen,
                query=f'{_quote(title)} filetype:pdf {_quote(term)}',
                platform="google",
                family="job_description_discovery",
                intent="description",
                entities=[
                    "title",
                    "company",
                    "job_description",
                    "requirements",
                ],
                weight=0.92,
                excludes=excludes,
            )

    # 4) Requirement discovery: qualifications / skills sections.
    for title in core_titles:
        for req in requirement_terms:
            _emit(
                dorks,
                seen,
                query=f'{_quote(title)} {_quote(req)}',
                platform="google",
                family="requirement_discovery",
                intent="requirements",
                entities=[
                    "requirements",
                    "title",
                    "company",
                    "job_description",
                ],
                weight=0.97,
                excludes=excludes,
            )

    # 5) Technical fit discovery: pair titles with actual stack words.
    for title in core_titles:
        for tech in technology_terms:
            _emit(
                dorks,
                seen,
                query=f'{_quote(title)} {_quote(tech)}',
                platform="google",
                family="tech_fit_discovery",
                intent="requirements",
                entities=[
                    "requirements",
                    "title",
                    "company",
                ],
                weight=0.95,
                excludes=excludes,
            )

    # 6) Company-specific career pages: preferred companies get highest priority.
    for company in company_terms:
        company_boost = 1.0 if company in _merge_terms(cfg.get("preferred_companies", []), cap=20) else 0.97
        for title in core_titles:
            for surface in surface_terms[:4]:
                _emit(
                    dorks,
                    seen,
                    query=f'{_quote(company)} {_quote(title)} {_quote(surface)}',
                    platform="google",
                    family="company_career_discovery",
                    intent="job",
                    entities=[
                        "company",
                        "title",
                        "location",
                        "application_link",
                    ],
                    weight=company_boost,
                    excludes=excludes,
                )

            for program in program_terms[:4]:
                _emit(
                    dorks,
                    seen,
                    query=f'{_quote(company)} {_quote(title)} {_quote(program)}',
                    platform="google",
                    family="company_career_discovery",
                    intent="program",
                    entities=[
                        "company",
                        "title",
                        "application_link",
                        "location",
                    ],
                    weight=company_boost,
                    excludes=excludes,
                )

    # 7) Program discovery: student programs, early careers, university hiring.
    for program in program_terms:
        for title in core_titles:
            _emit(
                dorks,
                seen,
                query=f'{_quote(program)} {_quote(title)}',
                platform="google",
                family="program_discovery",
                intent="program",
                entities=[
                    "title",
                    "company",
                    "application_link",
                    "location",
                ],
                weight=0.92,
                excludes=excludes,
            )

        for track in track_terms:
            _emit(
                dorks,
                seen,
                query=f'{_quote(program)} {_quote(track)}',
                platform="google",
                family="program_discovery",
                intent="program",
                entities=[
                    "title",
                    "company",
                    "application_link",
                    "location",
                ],
                weight=0.90,
                excludes=excludes,
            )

    # 8) Research discovery: very important for your profile.
    for research in research_terms:
        for title in core_titles:
            _emit(
                dorks,
                seen,
                query=f'{_quote(title)} {_quote(research)}',
                platform="google",
                family="research_discovery",
                intent="research",
                entities=[
                    "title",
                    "company",
                    "requirements",
                    "application_link",
                ],
                weight=0.96,
                excludes=excludes,
            )

        for company in company_terms:
            _emit(
                dorks,
                seen,
                query=f'{_quote(company)} {_quote(research)}',
                platform="google",
                family="research_discovery",
                intent="research",
                entities=[
                    "title",
                    "company",
                    "requirements",
                    "application_link",
                ],
                weight=0.98,
                excludes=excludes,
            )

    # 9) Remote discovery: only if remote is actually requested.
    if remote_requested:
        for title in core_titles:
            for remote in REMOTE_TERMS:
                _emit(
                    dorks,
                    seen,
                    query=f'{_quote(title)} {_quote(remote)} internship',
                    platform="google",
                    family="remote_discovery",
                    intent="remote",
                    entities=[
                        "title",
                        "company",
                        "location",
                        "application_link",
                    ],
                    weight=0.90,
                    excludes=excludes,
                )

    # 10) Paid / stipend discovery: exposes rewards/compensation.
    for title in core_titles:
        for salary in salary_terms:
            _emit(
                dorks,
                seen,
                query=f'{_quote(title)} {_quote(salary)}',
                platform="google",
                family="paid_discovery",
                intent="paid",
                entities=[
                    "title",
                    "company",
                    "salary",
                    "stipend",
                    "application_link",
                ],
                weight=0.88,
                excludes=excludes,
            )

    # 11) Startup discovery: useful for Wellfound startup boards.
    for title in _merge_terms(core_titles, track_terms, cap=8):
        _emit(
            dorks,
            seen,
            query=f'site:wellfound.com {_quote(title)}',
            platform="wellfound",
            family="startup_discovery",
            intent="job",
            entities=[
                "title",
                "company",
                "location",
                "application_link",
            ],
            weight=0.93,
            excludes=excludes,
        )

    for program in program_terms[:4]:
        _emit(
            dorks,
            seen,
            query=f'site:wellfound.com {_quote(program)}',
            platform="wellfound",
            family="startup_discovery",
            intent="program",
            entities=[
                "title",
                "company",
                "location",
                "application_link",
            ],
            weight=0.91,
            excludes=excludes,
        )

    # 12) LinkedIn Jobs discovery: good for broader internship indexing.
    for title in core_titles:
        _emit(
            dorks,
            seen,
            query=f'site:linkedin.com/jobs {_quote(title)}',
            platform="linkedin_jobs",
            family="linkedin_job_discovery",
            intent="job",
            entities=[
                "title",
                "company",
                "location",
                "application_link",
            ],
            weight=0.88,
            excludes=excludes,
        )

    # 13) Location-specific discovery if non-remote locations are present.
    for region in [r for r in regions if "remote" not in r.lower()]:
        for title in core_titles:
            _emit(
                dorks,
                seen,
                query=f'{_quote(title)} {_quote(region)} internship',
                platform="google",
                family="location_discovery",
                intent="location",
                entities=[
                    "title",
                    "company",
                    "location",
                    "application_link",
                ],
                weight=0.84,
                excludes=excludes,
            )

    # 14) GitHub discovery: lower priority, but useful for orgs and research-heavy roles.
    for tech in technology_terms[:10]:
        _emit(
            dorks,
            seen,
            query=f'site:github.com {_quote(tech)}',
            platform="github",
            family="github_discovery",
            intent="company",
            entities=[
                "company",
                "website",
            ],
            weight=0.80,
            excludes=excludes,
        )

    for research in research_terms[:6]:
        _emit(
            dorks,
            seen,
            query=f'site:github.com {_quote(research)}',
            platform="github",
            family="github_discovery",
            intent="company",
            entities=[
                "company",
                "website",
            ],
            weight=0.80,
            excludes=excludes,
        )

    return dorks