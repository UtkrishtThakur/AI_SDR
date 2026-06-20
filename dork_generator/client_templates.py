"""
client_templates.py
-------------------

Template bank for client-oriented dork generation.

Focus:
- finding people who may hire you
- finding company pages
- finding public contact routes
- finding public business email/contact pages

The email-oriented templates intentionally target public contact pages,
team/about pages, and visible business inbox signals on company websites.
"""

from __future__ import annotations

from typing import Final


PLATFORM_WEIGHTS: Final[dict[str, float]] = {
    "linkedin": 1.00,
    "wellfound": 0.96,
    "yc": 0.92,
    "github": 0.84,
    "x": 0.80,
    "reddit": 0.74,
    "crunchbase": 0.72,
    "google": 0.62,
    "company_site": 0.90,
    "contact_page": 0.88,
    "email_page": 0.86,
}


LINKEDIN_TEMPLATES: Final[list[str]] = [
    'site:linkedin.com/in "{client}"',
    'site:linkedin.com/in "{client}" "{technology}"',
    'site:linkedin.com/in "{client}" "{service}"',
    'site:linkedin.com/in "{client}" founder',
    'site:linkedin.com/in "{client}" CEO',
    'site:linkedin.com/in "{client}" CTO',
    'site:linkedin.com/in "{client}" startup',
    'site:linkedin.com/in "{client}" hiring',
    'site:linkedin.com/in "{technology}" founder',
    'site:linkedin.com/in "{technology}" startup',
    'site:linkedin.com/in "{service}" founder',
    'site:linkedin.com/in "{service}" startup',
]


GOOGLE_TEMPLATES: Final[list[str]] = [
    '"{service}" "{technology}" "{client}"',
    '"{service}" startup "{technology}"',
    '"looking for" "{technology}" "{service}"',
    '"need" "{service}" "{technology}"',
    '"hiring" "{service}" "{technology}"',
    '"{client}" "{service}"',
    '"{client}" "{technology}"',
    '"{service}" automation',
    '"{technology}" consultant',
    '"{technology}" integration',
    '"{service}" system',
    '"{service}" solution',
]


COMPANY_SITE_TEMPLATES: Final[list[str]] = [
    '"{client}" "contact us"',
    '"{client}" "about us"',
    '"{client}" "team"',
    '"{client}" "leadership"',
    '"{client}" "careers"',
    '"{client}" "work with us"',
    '"{client}" "{technology}"',
    '"{client}" "{service}"',
    '"{client}" "hire us"',
    '"{client}" "join"',
]


CONTACT_TEMPLATES: Final[list[str]] = [
    '"{client}" "contact"',
    '"{client}" "get in touch"',
    '"{client}" "talk to sales"',
    '"{client}" "request a demo"',
    '"{client}" "book a call"',
    '"{client}" "schedule a call"',
    '"{client}" "sales"',
    '"{client}" "support"',
    '"{client}" "email"',
    '"{client}" "partnership"',
]


EMAIL_DISCOVERY_TEMPLATES: Final[list[str]] = [
    '"{client}" "contact email"',
    '"{client}" "email"',
    '"{client}" "hello@"',
    '"{client}" "support@"',
    '"{client}" "sales@"',
    '"{client}" "founder email"',
    '"{client}" "CEO email"',
    '"{client}" "team email"',
    '"{client}" "contact us"',
    '"{client}" "get in touch"',
]


WELLFOUND_TEMPLATES: Final[list[str]] = [
    'site:wellfound.com "{client}"',
    'site:wellfound.com "{technology}"',
    'site:wellfound.com "{service}"',
    'site:wellfound.com startup "{technology}"',
    'site:wellfound.com founder "{technology}"',
    'site:wellfound.com hiring "{service}"',
    'site:wellfound.com "looking for" "{technology}"',
    'site:wellfound.com "remote" "{client}"',
]


YC_TEMPLATES: Final[list[str]] = [
    'site:ycombinator.com "{client}"',
    'site:ycombinator.com "{technology}"',
    'site:ycombinator.com "{service}"',
    'site:ycombinator.com startup "{technology}"',
    'site:ycombinator.com founder "{service}"',
    'site:ycombinator.com hiring "{technology}"',
    'site:ycombinator.com automation "{service}"',
    '"Y Combinator" "{client}" "{technology}"',
]


GITHUB_TEMPLATES: Final[list[str]] = [
    'site:github.com "{technology}" startup',
    'site:github.com "{service}" startup',
    'site:github.com "{client}"',
    'site:github.com "{technology}" "{service}"',
    'site:github.com "automation" "{technology}"',
    'site:github.com "backend" "{technology}"',
    'site:github.com "devops" "{technology}"',
    'site:github.com "ml" "{technology}"',
]


X_TEMPLATES: Final[list[str]] = [
    'site:x.com "{client}"',
    'site:x.com founder "{technology}"',
    'site:x.com startup "{service}"',
    'site:x.com "{technology}" hiring',
    'site:x.com "{service}" automation',
    'site:x.com "{client}" founder',
    'site:x.com "{technology}" startup',
    'site:x.com "looking for" "{service}"',
]


REDDIT_TEMPLATES: Final[list[str]] = [
    'site:reddit.com startup backend help',
    'site:reddit.com automation business',
    'site:reddit.com "{technology}" startup',
    'site:reddit.com "{service}" founder',
    'site:reddit.com "{client}"',
    'site:reddit.com "looking for" "{technology}"',
    'site:reddit.com "hire" "{service}"',
    'site:reddit.com "need" "{service}"',
]


CRUNCHBASE_TEMPLATES: Final[list[str]] = [
    'site:crunchbase.com "{client}"',
    'site:crunchbase.com "{technology}" startup',
    'site:crunchbase.com "{service}"',
    'site:crunchbase.com founder "{technology}"',
    'site:crunchbase.com hiring "{service}"',
    'site:crunchbase.com "early stage" "{client}"',
]


ALL_CLIENT_TEMPLATE_GROUPS: Final[dict[str, list[str]]] = {
    "linkedin": LINKEDIN_TEMPLATES,
    "google": GOOGLE_TEMPLATES,
    "company_site": COMPANY_SITE_TEMPLATES,
    "contact_page": CONTACT_TEMPLATES,
    "email_page": EMAIL_DISCOVERY_TEMPLATES,
    "wellfound": WELLFOUND_TEMPLATES,
    "yc": YC_TEMPLATES,
    "github": GITHUB_TEMPLATES,
    "x": X_TEMPLATES,
    "reddit": REDDIT_TEMPLATES,
    "crunchbase": CRUNCHBASE_TEMPLATES,
}