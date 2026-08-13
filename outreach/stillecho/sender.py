"""SMTP delivery.

The tool used to have no transport at all. It has one now because sending by
hand doesn't survive running two businesses — but the risk that made "no
transport" attractive is real, so it's fenced rather than removed:

- dry run is the default; real delivery needs an explicit --confirm
- a per-run cap and a delay between messages keep a free mailbox under its
  provider limits, which is what stops the account being throttled
- every address sent to is appended to a log, and the log is consulted before
  the next send, so a repeated run cannot mail the same shop twice
- a draft missing its opt-out line or postal address is refused, not sent

Credentials come from the environment. Nothing here writes one to disk.
"""

from __future__ import annotations

import csv
import os
import smtplib
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Callable, Iterable

# Free Gmail allows roughly 500 recipients/day; well under it is the point.
DEFAULT_DAILY_CAP = 40
DEFAULT_DELAY_SECONDS = 20

SENT_LOG_FIELDS = ["sent_at", "to", "company", "subject", "campaign", "tier", "score"]


class SendError(RuntimeError):
    pass


@dataclass(frozen=True)
class Credentials:
    host: str
    port: int
    user: str
    password: str

    @classmethod
    def from_env(cls) -> "Credentials":
        missing = [
            name
            for name in ("STILLECHO_SMTP_USER", "STILLECHO_SMTP_PASS")
            if not os.environ.get(name)
        ]
        if missing:
            raise SendError(
                "missing credentials in the environment: "
                + ", ".join(missing)
                + "\nFor Gmail, create an App Password and export it — never put it in config.json."
            )
        return cls(
            host=os.environ.get("STILLECHO_SMTP_HOST", "smtp.gmail.com"),
            port=int(os.environ.get("STILLECHO_SMTP_PORT", "465")),
            user=os.environ["STILLECHO_SMTP_USER"],
            password=os.environ["STILLECHO_SMTP_PASS"],
        )


@dataclass
class SendReport:
    considered: int = 0
    sent: int = 0
    skipped_already_sent: int = 0
    skipped_opted_out: int = 0
    refused: list[str] = field(default_factory=list)
    capped: int = 0
    dry_run: bool = True

    def summary(self) -> str:
        head = "DRY RUN — nothing was sent" if self.dry_run else "SENT"
        lines = [
            head,
            f"considered      {self.considered}",
            f"{'would send' if self.dry_run else 'sent':<15} {self.sent}",
        ]
        if self.skipped_already_sent:
            lines.append(f"already mailed  {self.skipped_already_sent}")
        if self.skipped_opted_out:
            lines.append(f"opted out       {self.skipped_opted_out}")
        if self.capped:
            lines.append(f"held by cap     {self.capped}")
        if self.refused:
            lines.append(f"refused         {len(self.refused)}")
            lines += [f"  · {r}" for r in self.refused]
        return "\n".join(lines)


@dataclass
class ParsedDraft:
    to: str
    subject: str
    body: str
    tier: str
    score: str
    path: Path


def parse_draft(path: Path) -> ParsedDraft:
    """Read a draft file back. Headers first, blank line, then the body."""
    raw = path.read_text(encoding="utf-8")
    header_block, _, body = raw.partition("\n\n")
    headers: dict[str, str] = {}
    for line in header_block.splitlines():
        key, _, value = line.partition(":")
        if value:
            headers[key.strip().lower()] = value.strip()

    if not headers.get("to") or not headers.get("subject"):
        raise SendError(f"{path.name}: draft is missing a To or Subject header")

    return ParsedDraft(
        to=headers["to"],
        subject=headers["subject"],
        body=body.strip("\n"),
        tier=headers.get("x-stillecho-tier", ""),
        score=headers.get("x-stillecho-score", ""),
        path=path,
    )


def load_sent_log(path: Path) -> set[str]:
    if not path.exists():
        return set()
    with path.open(newline="", encoding="utf-8-sig") as fh:
        return {(row.get("to") or "").strip().lower() for row in csv.DictReader(fh) if row.get("to")}


def load_optouts(paths: Iterable[Path]) -> set[str]:
    """Addresses that asked to be left alone. Checked on every run, forever."""
    out: set[str] = set()
    for path in paths:
        if not path.exists():
            continue
        with path.open(newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                lowered = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
                address = lowered.get("to") or lowered.get("email") or lowered.get("contact_email")
                if address:
                    out.add(address.lower())
    return out


def append_sent(path: Path, draft: ParsedDraft, campaign: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=SENT_LOG_FIELDS)
        if new:
            writer.writeheader()
        writer.writerow(
            {
                "sent_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "to": draft.to,
                "company": "",
                "subject": draft.subject,
                "campaign": campaign,
                "tier": draft.tier,
                "score": draft.score,
            }
        )


def build_message(draft: ParsedDraft, from_addr: str, from_name: str, reply_to: str = "") -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = f"{from_name} <{from_addr}>" if from_name else from_addr
    msg["To"] = draft.to
    msg["Subject"] = draft.subject
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(draft.body)
    return msg


def smtp_transport(creds: Credentials) -> Callable[[EmailMessage], None]:
    """Open one authenticated connection and reuse it for the batch."""
    server = smtplib.SMTP_SSL(creds.host, creds.port, timeout=30)
    server.login(creds.user, creds.password)

    def send(msg: EmailMessage) -> None:
        server.send_message(msg)

    send.close = server.quit  # type: ignore[attr-defined]
    return send


def send_batch(
    drafts: list[ParsedDraft],
    *,
    from_addr: str,
    from_name: str,
    campaign: str,
    postal_address: str,
    optout_marker: str,
    sent_log: Path,
    optout_paths: Iterable[Path] = (),
    transport: Callable[[EmailMessage], None] | None = None,
    confirm: bool = False,
    cap: int = DEFAULT_DAILY_CAP,
    delay_seconds: float = DEFAULT_DELAY_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> SendReport:
    report = SendReport(dry_run=not confirm, considered=len(drafts))
    already = load_sent_log(sent_log)
    opted_out = load_optouts(optout_paths)

    for draft in drafts:
        address = draft.to.lower()

        if address in opted_out:
            report.skipped_opted_out += 1
            continue
        if address in already:
            report.skipped_already_sent += 1
            continue

        # Commercial mail needs a working opt-out and a real postal address.
        # Refusing here is cheaper than discovering it after 40 sends.
        if optout_marker and optout_marker.lower() not in draft.body.lower():
            report.refused.append(f"{draft.path.name}: no opt-out line in the body")
            continue
        if postal_address and postal_address.lower() not in draft.body.lower():
            report.refused.append(f"{draft.path.name}: no postal address in the body")
            continue

        if report.sent >= cap:
            report.capped += 1
            continue

        if confirm:
            if transport is None:
                raise SendError("confirmed send requires a transport")
            transport(build_message(draft, from_addr, from_name, reply_to=from_addr))
            append_sent(sent_log, draft, campaign)
            already.add(address)
            if delay_seconds:
                sleep(delay_seconds)

        report.sent += 1

    return report
