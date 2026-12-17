from dataclasses import dataclass
from datetime import datetime


@dataclass
class Job:
    """Normalized job posting. Every source adapter must produce this."""
    source: str
    external_id: str
    title: str
    company: str
    location: str
    url: str
    description: str = ""
    posted_at: datetime | None = None
