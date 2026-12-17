import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

import yaml

from app.schema import Job

_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*)?(?:years|yrs|year)\b", re.I)


def _has(term: str, text: str) -> bool:
    # whole-word-ish match that also works for terms like "c++"
    return re.search(rf"(?<!\w){re.escape(term.lower())}(?!\w)", text) is not None


@dataclass
class JobFilter:
    include_keywords: list[str] = field(default_factory=list)
    exclude_keywords: list[str] = field(default_factory=list)
    locations: list[str] = field(default_factory=list)
    exclude_companies: list[str] = field(default_factory=list)
    max_age_days: int | None = None
    max_experience_years: int | None = None
    search_description: bool = False

    @classmethod
    def from_yaml(cls, path: str) -> "JobFilter":
        with open(path) as f:
            return cls(**(yaml.safe_load(f) or {}))

    def matches(self, job: Job, now: datetime | None = None) -> bool:
        title = job.title.lower()
        body = f"{title} {job.description.lower()}" if self.search_description else title

        if job.company.lower() in [c.lower() for c in self.exclude_companies]:
            return False
        if any(_has(k, title) for k in self.exclude_keywords):
            return False
        if self.include_keywords and not any(_has(k, body) for k in self.include_keywords):
            return False
        if self.locations:
            loc = job.location.lower()
            if not any(l.lower() in loc for l in self.locations):
                return False
        if self.max_age_days is not None and job.posted_at is not None:
            now = now or datetime.now(timezone.utc)
            if (now - job.posted_at).days > self.max_age_days:
                return False
        if self.max_experience_years is not None:
            years = [int(m) for m in _YEARS.findall(f"{title} {job.description}")]
            # heuristic: the smallest "N years" mention is usually the minimum requirement
            if years and min(years) > self.max_experience_years:
                return False
        return True
