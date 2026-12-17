from app.http import get_json
from app.schema import Job
from app.sources.base import Source
from app.text import parse_iso, strip_html

API = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"


class GreenhouseSource(Source):
    def __init__(self, token: str, company: str | None = None):
        self.token = token
        self.company = company or token
        self.name = f"greenhouse:{token}"

    def fetch(self) -> list[Job]:
        data = get_json(API.format(token=self.token), params={"content": "true"})
        return [self.parse(j) for j in data.get("jobs", [])]

    def parse(self, j: dict) -> Job:
        return Job(
            source=self.name,
            external_id=str(j["id"]),
            title=j.get("title", "").strip(),
            company=self.company,
            location=(j.get("location") or {}).get("name", ""),
            url=j.get("absolute_url", ""),
            description=strip_html(j.get("content")),
            posted_at=parse_iso(j.get("first_published") or j.get("updated_at")),
        )
