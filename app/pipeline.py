import logging

from sqlalchemy import select

from app.models import JobRow

log = logging.getLogger(__name__)


def run_once(session_factory, sources, job_filter, notifier, baseline: bool = False) -> dict:
    """fetch -> dedupe -> filter -> store -> email digest.

    baseline=True stores everything currently open as already-seen, so your first
    real run doesn't email hundreds of old postings.
    """
    stats = {"fetched": 0, "new": 0, "matched": 0, "sent": 0, "errors": 0}
    with session_factory() as session:
        for src in sources:
            try:
                jobs = src.fetch()
            except Exception:
                log.exception("Source failed: %s", src.name)
                stats["errors"] += 1
                continue
            if not jobs:
                log.warning("Source returned 0 jobs (site changed or slug wrong?): %s", src.name)

            known = set(session.scalars(
                select(JobRow.external_id).where(JobRow.source == src.name)))
            for job in jobs:
                stats["fetched"] += 1
                if job.external_id in known:
                    continue
                known.add(job.external_id)
                stats["new"] += 1
                is_match = job_filter.matches(job)
                stats["matched"] += int(is_match)
                session.add(JobRow(
                    source=job.source, external_id=job.external_id, title=job.title[:300],
                    company=job.company, location=job.location[:300], url=job.url[:1000],
                    description=job.description, posted_at=job.posted_at,
                    notified=baseline or not is_match,
                ))
            session.commit()

        pending = session.scalars(
            select(JobRow).where(JobRow.notified.is_(False))
            .order_by(JobRow.company, JobRow.title)).all()
        if pending:
            try:
                notifier.send_digest(pending)
            except Exception:
                log.exception("Notification failed; will retry on the next run")
                stats["errors"] += 1
            else:
                for row in pending:
                    row.notified = True
                session.commit()
                stats["sent"] = len(pending)
    log.info("Run complete: %s", stats)
    return stats
