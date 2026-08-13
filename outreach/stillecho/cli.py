"""Command line entry point: `python -m stillecho <command>`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import sender, sources
from .pipeline import load_config, run

DRAFT_BANNER = """
Drafts written to disk. Nothing has been sent.

  1. Read them. Fix anything that reads like a template — you only get one
     first impression per shop, and this list is finite.
  2. `stillecho send` to deliver. It dry-runs unless you pass --confirm.
  3. The /demo links carry UTM tags, so replies and demo views trace back
     to the shop they came from.
"""

SOURCE_BANNER = """
No contacts were invented. Rows in needs-email.csv are real businesses whose
owner's address the source didn't carry — find it, paste it into the
contact_email column, and move the row into your prospects file.
"""


def _cmd_source(args: argparse.Namespace) -> int:
    for path in [args.input, *(args.suppress or [])]:
        if not path.exists():
            print(f"error: {path} not found", file=sys.stderr)
            return 2

    try:
        constants = sources.parse_constants(args.set or [])
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    report = sources.ImportReport()

    if args.input.suffix.lower() == ".json":
        records = sources.from_places_json(args.input, args.label)
    else:
        records = sources.from_csv(args.input, args.label, report)

    sources.apply_constants(records, constants)

    suppression = sources.load_suppression(args.suppress or [])
    ready, pending = sources.normalise(records, suppression, report)

    args.out.mkdir(parents=True, exist_ok=True)
    sources.write_csv(args.out / "prospects.csv", ready)
    sources.write_csv(args.out / "needs-email.csv", pending)

    print(report.summary())
    print(f"\noutput → {args.out.resolve()}")
    print(SOURCE_BANNER.rstrip())
    return 0


def _cmd_draft(args: argparse.Namespace) -> int:
    for path in (args.prospects, args.config):
        if not path.exists():
            print(f"error: {path} not found", file=sys.stderr)
            return 2
    try:
        report = run(args.prospects, args.config, args.out)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(report.summary())
    print(f"\noutput → {args.out.resolve()}")
    print(DRAFT_BANNER.rstrip())
    return 0


def _cmd_send(args: argparse.Namespace) -> int:
    if not args.drafts.is_dir():
        print(f"error: {args.drafts} is not a directory", file=sys.stderr)
        return 2

    try:
        cfg = load_config(args.config)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    paths = sorted(args.drafts.glob("*.txt"))
    if not paths:
        print(f"error: no drafts found in {args.drafts}", file=sys.stderr)
        return 2

    try:
        drafts = [sender.parse_draft(p) for p in paths]
    except sender.SendError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    transport = None
    close = None
    try:
        if args.confirm:
            creds = sender.Credentials.from_env()
            transport = sender.smtp_transport(creds)
            close = getattr(transport, "close", None)
            from_addr = args.from_addr or creds.user
        else:
            from_addr = args.from_addr or "dry-run@localhost"

        report = sender.send_batch(
            drafts,
            from_addr=from_addr,
            from_name=cfg["sender_name"],
            campaign=cfg["campaign"],
            postal_address=cfg["postal_address"],
            optout_marker=cfg["optout_line"],
            sent_log=args.sent_log,
            optout_paths=args.optouts or [],
            transport=transport,
            confirm=args.confirm,
            cap=args.cap,
            delay_seconds=args.delay,
        )
    except sender.SendError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        if close:
            close()

    print(report.summary())
    if report.dry_run:
        print("\nRe-run with --confirm to send for real.")
    else:
        print(f"\nlogged to {args.sent_log}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="stillecho",
        description="Score an imported prospect list and render outreach drafts. Never sends.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_source = sub.add_parser("source", help="normalise a raw export into the prospect schema")
    p_source.add_argument("--input", required=True, type=Path, help="raw CSV, or Places API JSON")
    p_source.add_argument("--label", default="import", help="value recorded in the source column")
    p_source.add_argument(
        "--suppress",
        type=Path,
        action="append",
        help="CSV of shops already contacted; repeatable",
    )
    p_source.add_argument(
        "--set",
        action="append",
        metavar="FIELD=VALUE",
        help="stamp a known-constant column on every row, e.g. --set industry=hvac; repeatable",
    )
    p_source.add_argument("--out", type=Path, default=Path("lists"))
    p_source.set_defaults(func=_cmd_source)

    p_draft = sub.add_parser("draft", help="score a prospect list and render drafts")
    p_draft.add_argument("--prospects", required=True, type=Path, help="input CSV of real prospects")
    p_draft.add_argument("--config", required=True, type=Path, help="campaign config JSON")
    p_draft.add_argument("--out", type=Path, default=Path("out"))
    p_draft.set_defaults(func=_cmd_draft)

    p_send = sub.add_parser("send", help="send rendered drafts over SMTP (dry run unless --confirm)")
    p_send.add_argument("--drafts", required=True, type=Path, help="directory of rendered drafts")
    p_send.add_argument("--config", required=True, type=Path)
    p_send.add_argument(
        "--confirm",
        action="store_true",
        help="actually deliver. Without this the run is a dry run.",
    )
    p_send.add_argument("--from-addr", dest="from_addr", default="", help="defaults to the SMTP user")
    p_send.add_argument("--sent-log", type=Path, default=Path("lists/sent.csv"))
    p_send.add_argument(
        "--optouts",
        type=Path,
        action="append",
        help="CSV of addresses that asked to stop; repeatable",
    )
    p_send.add_argument("--cap", type=int, default=sender.DEFAULT_DAILY_CAP, help="max messages this run")
    p_send.add_argument(
        "--delay", type=float, default=sender.DEFAULT_DELAY_SECONDS, help="seconds between messages"
    )
    p_send.set_defaults(func=_cmd_send)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
