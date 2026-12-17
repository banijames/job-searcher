from datetime import datetime, timezone

from app.http import get_json
from app.schema import Job
from app.sources.base import Source

API = "https://api.lever.co/v0/postings/{token}"


class LeverSource(Source):
    def __init__(self, token: str, company: str | None = None):
        self.token = token
        self.company = company or token
        self.name = f"lever:{token}"

    def fetch(self) -> list[Job]:
        data = get_json(API.format(token=self.token), params={"mode": "json"})
        return [self.parse(j) for j in data]

    def parse(self, j: dict) -> Job:
        created = j.get("createdAt")
        return Job(
            source=self.name,
            external_id=str(j["id"]),
            title=j.get("text", "").strip(),
            company=self.company,
            location=(j.get("categories") or {}).get("location", "") or "",
            url=j.get("hostedUrl", ""),
            description=j.get("descriptionPlain", "") or "",
            posted_at=datetime.fromtimestamp(created / 1000, tz=timezone.utc) if created else None,
        )
