import logging
import time

import httpx

log = logging.getLogger(__name__)
HEADERS = {"User-Agent": "personal-job-alert-bot/0.1"}


def get_json(url: str, params: dict | None = None, retries: int = 3, timeout: float = 20.0):
    """GET with retry + exponential backoff. Client errors (4xx) are not retried."""
    delay = 1.0
    for attempt in range(1, retries + 1):
        try:
            r = httpx.get(url, params=params, timeout=timeout, headers=HEADERS)
            r.raise_for_status()
            return r.json()
        except (httpx.HTTPError, ValueError) as e:
            client_error = isinstance(e, httpx.HTTPStatusError) and e.response.status_code < 500
            if attempt == retries or client_error:
                raise
            log.warning("GET %s failed (%s); retry %d in %.0fs", url, e, attempt, delay)
            time.sleep(delay)
            delay *= 2
