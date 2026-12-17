import html
import logging
import smtplib
from email.message import EmailMessage

log = logging.getLogger(__name__)


def build_message(jobs, sender: str, to: str) -> EmailMessage:
    n = len(jobs)
    msg = EmailMessage()
    msg["Subject"] = f"{n} new job{'s' if n != 1 else ''} matching your filters"
    msg["From"] = sender
    msg["To"] = to

    text_lines, html_items = [], []
    for j in jobs:
        meta = " | ".join(x for x in (j.company, j.location) if x)
        text_lines.append(f"- {j.title} ({meta})\n  {j.url}")
        html_items.append(
            f'<li><a href="{html.escape(j.url)}"><b>{html.escape(j.title)}</b></a>'
            f"<br><span style='color:#666'>{html.escape(meta)}</span></li>"
        )
    msg.set_content("New openings:\n\n" + "\n".join(text_lines))
    msg.add_alternative(f"<h3>New openings</h3><ul>{''.join(html_items)}</ul>", subtype="html")
    return msg


class EmailNotifier:
    def __init__(self, user: str, app_password: str, to: str,
                 host: str = "smtp.gmail.com", port: int = 465):
        self.user, self.password, self.to = user, app_password, to
        self.host, self.port = host, port

    def send_digest(self, jobs) -> None:
        msg = build_message(jobs, self.user, self.to)
        with smtplib.SMTP_SSL(self.host, self.port, timeout=30) as smtp:
            smtp.login(self.user, self.password)
            smtp.send_message(msg)
        log.info("Emailed %d jobs to %s", len(jobs), self.to)


class ConsoleNotifier:
    """Fallback when no SMTP credentials are configured: just prints the digest."""
    def send_digest(self, jobs) -> None:
        print(f"\n=== {len(jobs)} new matching jobs ===")
        for j in jobs:
            print(f"- {j.title} | {j.company} | {j.location}\n  {j.url}")
