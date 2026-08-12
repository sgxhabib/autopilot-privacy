"""Command line entry point: `python -m stillecho <command>`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import sources
from .pipeline import run

DRAFT_BANNER = """
Drafts written to disk. Nothing has been sent.

Next steps are manual and stay that way:
  1. Read the drafts. Fix anything that reads like a template.
  2. Send from your inbox, or paste into Polsia if you want its credits used.
  3. The /demo links carry UTM tags — Polsia's automation takes over on click.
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

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
