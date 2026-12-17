import argparse
import logging
import os
import time

from dotenv import load_dotenv

from app.db import make_session_factory
from app.filters import JobFilter
from app.notifier import ConsoleNotifier, EmailNotifier
from app.pipeline import run_once
from app.sources import load_sources

log = logging.getLogger("jobsearcher")


def build_notifier():
    user, pw = os.getenv("SMTP_USER"), os.getenv("SMTP_APP_PASSWORD")
    if user and pw:
        return EmailNotifier(user, pw, os.getenv("MAIL_TO", user))
    log.warning("SMTP_USER / SMTP_APP_PASSWORD not set; printing digests to the console instead")
    return ConsoleNotifier()


def main():
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    parser = argparse.ArgumentParser(prog="jobsearcher")
    parser.add_argument("command", choices=["run", "serve"],
                        help="run = one pass; serve = repeat every INTERVAL_MINUTES")
    parser.add_argument("--baseline", action="store_true",
                        help="mark everything currently open as seen without emailing")
    args = parser.parse_args()

    Session = make_session_factory(os.getenv("DATABASE_URL", "sqlite:///jobs.db"))
    notifier = build_notifier()
    interval = int(os.getenv("INTERVAL_MINUTES", "120")) * 60

    def cycle(baseline=False):
        # reload config each cycle so edits to the YAML files apply without a restart
        sources = load_sources(os.getenv("COMPANIES_PATH", "config/companies.yaml"))
        job_filter = JobFilter.from_yaml(os.getenv("FILTERS_PATH", "config/filters.yaml"))
        return run_once(Session, sources, job_filter, notifier, baseline=baseline)

    if args.command == "run":
        cycle(args.baseline)
        return
    first = args.baseline
    while True:
        try:
            cycle(first)
        except Exception:
            log.exception("Cycle crashed; continuing")
        first = False
        time.sleep(interval)


if __name__ == "__main__":
    main()
