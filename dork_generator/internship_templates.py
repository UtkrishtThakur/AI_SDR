"""
internship_templates.py
-----------------------

Template bank for internship-oriented dork generation.

Focus:
- direct application pages
- internships on ATS platforms
- company career pages
- internship keyword discovery
- entry-level role discovery
"""

from __future__ import annotations

from typing import Final


PLATFORM_WEIGHTS: Final[dict[str, float]] = {
    "greenhouse": 1.00,
    "lever": 0.98,
    "ashby": 0.96,
    "workday": 0.95,
    "wellfound": 0.92,
    "linkedin_jobs": 0.88,
    "company_careers": 0.90,
    "google": 0.70,
    "research_lab": 0.84,
    "smartrecruiters": 0.93,
}


GREENHOUSE_TEMPLATES: Final[list[str]] = [
    'site:boards.greenhouse.io "{role}"',
    'site:boards.greenhouse.io "{role}" internship',
    'site:boards.greenhouse.io "{technology}" intern',
    'site:boards.greenhouse.io "{technology}" internship',
    'site:boards.greenhouse.io "{domain}" intern',
    'site:boards.greenhouse.io "{domain}" internship',
    'site:boards.greenhouse.io "apply" "{role}"',
    'site:boards.greenhouse.io "jobs" "{technology}"',
]


LEVER_TEMPLATES: Final[list[str]] = [
    'site:jobs.lever.co "{role}"',
    'site:jobs.lever.co "{role}" internship',
    'site:jobs.lever.co "{technology}" intern',
    'site:jobs.lever.co "{technology}" internship',
    'site:jobs.lever.co "{domain}" intern',
    'site:jobs.lever.co "{domain}" internship',
    'site:jobs.lever.co "apply" "{role}"',
    'site:jobs.lever.co "careers" "{technology}"',
]


ASHBY_TEMPLATES: Final[list[str]] = [
    'site:jobs.ashbyhq.com "{role}"',
    'site:jobs.ashbyhq.com "{role}" internship',
    'site:jobs.ashbyhq.com "{technology}" intern',
    'site:jobs.ashbyhq.com "{technology}" internship',
    'site:jobs.ashbyhq.com "{domain}" intern',
    'site:jobs.ashbyhq.com "{domain}" internship',
    'site:jobs.ashbyhq.com "apply" "{role}"',
    'site:jobs.ashbyhq.com "open roles" "{technology}"',
]


WORKDAY_TEMPLATES: Final[list[str]] = [
    'site:myworkdayjobs.com "{role}"',
    'site:myworkdayjobs.com "{role}" internship',
    'site:myworkdayjobs.com "{technology}" intern',
    'site:myworkdayjobs.com "{technology}" internship',
    'site:myworkdayjobs.com "{domain}" intern',
    'site:myworkdayjobs.com "{domain}" internship',
    'site:myworkdayjobs.com "student" "{role}"',
    'site:myworkdayjobs.com "early career" "{technology}"',
]


WELLFOUND_TEMPLATES: Final[list[str]] = [
    'site:wellfound.com "{role}"',
    'site:wellfound.com "{role}" internship',
    'site:wellfound.com "{technology}" intern',
    'site:wellfound.com "{technology}" internship',
    'site:wellfound.com "{domain}" intern',
    'site:wellfound.com "{domain}" internship',
    'site:wellfound.com "entry level" "{role}"',
    'site:wellfound.com "remote" "{technology}" internship',
]


LINKEDIN_JOB_TEMPLATES: Final[list[str]] = [
    'site:linkedin.com/jobs "{role}" internship',
    'site:linkedin.com/jobs "{technology}" intern',
    'site:linkedin.com/jobs "{technology}" internship',
    'site:linkedin.com/jobs "{domain}" intern',
    'site:linkedin.com/jobs "{role}" entry level',
    'site:linkedin.com/jobs "{role}" graduate',
    'site:linkedin.com/jobs "{role}" new grad',
    'site:linkedin.com/jobs "{technology}" new grad',
]


COMPANY_CAREERS_TEMPLATES: Final[list[str]] = [
    '"{role}" internship apply now',
    '"{technology}" intern apply now',
    '"{technology}" internship apply now',
    '"{domain}" internship apply now',
    '"{role}" careers',
    '"{technology}" careers',
    '"{domain}" careers',
    '"{role}" open positions',
    '"{technology}" open positions',
    '"{domain}" open positions',
]


RESEARCH_LAB_TEMPLATES: Final[list[str]] = [
    '"{domain}" internship',
    '"{technology}" research internship',
    '"machine learning" internship "{technology}"',
    '"research lab" internship "{role}"',
    '"AI research" internship "{technology}"',
    '"computer vision" internship',
    '"NLP" internship "{technology}"',
    '"devops" internship "{technology}"',
]


SMARTRECRUITERS_TEMPLATES: Final[list[str]] = [
    'site:jobs.smartrecruiters.com "{role}"',
    'site:jobs.smartrecruiters.com "{role}" internship',
    'site:jobs.smartrecruiters.com "{technology}" intern',
    'site:jobs.smartrecruiters.com "{technology}" internship',
    'site:jobs.smartrecruiters.com "{domain}" intern',
    'site:jobs.smartrecruiters.com "{domain}" internship',
    'site:jobs.smartrecruiters.com "student" "{role}"',
    'site:jobs.smartrecruiters.com "graduate" "{technology}"',
]


GOOGLE_TEMPLATES: Final[list[str]] = [
    '"{role}" internship',
    '"{role}" apply now',
    '"{technology}" intern',
    '"{technology}" internship apply',
    '"{domain}" internship',
    '"entry level" "{role}"',
    '"new grad" "{role}"',
    '"graduate" "{technology}"',
    '"student" "{role}"',
    '"career" "{technology}" internship',
]


ALL_INTERNSHIP_TEMPLATE_GROUPS: Final[dict[str, list[str]]] = {
    "greenhouse": GREENHOUSE_TEMPLATES,
    "lever": LEVER_TEMPLATES,
    "ashby": ASHBY_TEMPLATES,
    "workday": WORKDAY_TEMPLATES,
    "wellfound": WELLFOUND_TEMPLATES,
    "linkedin_jobs": LINKEDIN_JOB_TEMPLATES,
    "company_careers": COMPANY_CAREERS_TEMPLATES,
    "research_lab": RESEARCH_LAB_TEMPLATES,
    "smartrecruiters": SMARTRECRUITERS_TEMPLATES,
    "google": GOOGLE_TEMPLATES,
}