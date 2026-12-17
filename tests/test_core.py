from datetime import datetime, timedelta, timezone

import pytest

from app.db import make_session_factory
from app.filters import JobFilter
from app.notifier import build_message
from app.pipeline import run_once
from app.schema import Job
from app.sources.base import Source
from app.sources.greenhouse import GreenhouseSource
from app.sources.lever import LeverSource

NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


def job(title="Backend Engineer", location="Bengaluru, India", desc="", days_old=1, company="Acme", ext="1"):
    return Job("fake", ext, title, company, location, f"https://x/{ext}", desc, NOW - timedelta(days=days_old))


FILTER = JobFilter(
    include_keywords=["backend", "c++"],
    exclude_keywords=["senior"],
    locations=["india", "remote"],
    max_age_days=7,
    max_experience_years=3,
)


def test_filter_accepts_good_match():
    assert FILTER.matches(job(), now=NOW)


@pytest.mark.parametrize("j", [
    job(title="Senior Backend Engineer"),          # excluded keyword
    job(title="Product Designer"),                 # no include keyword
    job(location="London, UK"),                    # wrong location
    job(days_old=30),                              # too old
    job(desc="Requires 5+ years of experience"),   # too senior
    job(title="Backend Engineer", company="Acme", ext="9"),  # control: should pass (see below)
])
def test_filter_rejects(j):
    if j.external_id == "9":
        assert FILTER.matches(j, now=NOW)
    else:
        assert not FILTER.matches(j, now=NOW)


def test_filter_keyword_boundaries_and_symbols():
    f = JobFilter(include_keywords=["c++", "sde"])
    assert f.matches(job(title="C++ Developer"))
    assert f.matches(job(title="SDE II"))
    assert not f.matches(job(title="Presidential Aide"))  # "sde" inside a word must not match


def test_greenhouse_parse():
    s = GreenhouseSource("acme", "Acme")
    j = s.parse({
        "id": 42, "title": " Backend Engineer ", "absolute_url": "https://boards.greenhouse.io/acme/jobs/42",
        "location": {"name": "Bengaluru"}, "updated_at": "2026-12-01T10:00:00-05:00",
        "content": "&lt;p&gt;Build &amp;amp; ship APIs&lt;/p&gt;",
    })
    assert j.external_id == "42" and j.title == "Backend Engineer"
    assert j.description == "Build & ship APIs"
    assert j.posted_at.tzinfo is not None


def test_lever_parse():
    s = LeverSource("acme", "Acme")
    j = s.parse({"id": "abc", "text": "SDE", "hostedUrl": "https://jobs.lever.co/acme/abc",
                 "categories": {"location": "Remote"}, "createdAt": 1764633600000,
                 "descriptionPlain": "hello"})
    assert j.location == "Remote" and j.posted_at.year == 2025


class FakeSource(Source):
    name = "fake"

    def __init__(self, jobs):
        self.jobs = jobs

    def fetch(self):
        return self.jobs


class BrokenSource(Source):
    name = "broken"

    def fetch(self):
        raise RuntimeError("site down")


class Recorder:
    def __init__(self, fail=False):
        self.batches, self.fail = [], fail

    def send_digest(self, jobs):
        if self.fail:
            raise RuntimeError("smtp down")
        self.batches.append([j.title for j in jobs])


@pytest.fixture
def Session(tmp_path):
    return make_session_factory(f"sqlite:///{tmp_path/'t.db'}")


def test_pipeline_dedupes_and_only_emails_new_matches(Session):
    f = JobFilter(include_keywords=["backend"])
    n = Recorder()
    src = FakeSource([job(ext="1"), job(title="Designer", ext="2")])
    s1 = run_once(Session, [src], f, n)
    assert n.batches == [["Backend Engineer"]] and s1["new"] == 2 and s1["sent"] == 1

    s2 = run_once(Session, [src], f, n)           # nothing new -> no second email
    assert s2["new"] == 0 and len(n.batches) == 1

    src.jobs.append(job(title="Backend Dev", ext="3"))
    run_once(Session, [src], f, n)
    assert n.batches[-1] == ["Backend Dev"]


def test_pipeline_baseline_marks_seen_without_email(Session):
    n = Recorder()
    run_once(Session, [FakeSource([job()])], JobFilter(), n, baseline=True)
    assert n.batches == []


def test_pipeline_survives_broken_source_and_retries_failed_email(Session):
    f = JobFilter()
    bad = Recorder(fail=True)
    stats = run_once(Session, [BrokenSource(), FakeSource([job()])], f, bad)
    assert stats["errors"] == 2 and stats["sent"] == 0       # broken source + failed email

    good = Recorder()
    run_once(Session, [FakeSource([job()])], f, good)        # same job is retried, not lost
    assert good.batches == [["Backend Engineer"]]


def test_email_message_escapes_html():
    j = job(title="<script>x</script> Dev")
    msg = build_message([j], "a@b.com", "c@d.com")
    html_part = msg.get_body(preferencelist=("html",)).get_content()
    assert "<script>" not in html_part and "&lt;script&gt;" in html_part
    assert msg["Subject"] == "1 new job matching your filters"
