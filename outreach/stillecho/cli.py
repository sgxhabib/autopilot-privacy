"""Command line entry point: `python -m stillecho`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .pipeline import run

BANNER = """
Drafts written to disk. Nothing has been sent.

Next steps are manual and stay that way:
  1. Read the drafts. Fix anything that reads like a template.
  2. Send from your inbox, or paste into Polsia if you want its credits used.
  3. The /demo links carry UTM tags — Polsia's automation takes over on click.
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="stillecho",
        description="Score an imported prospect list and render outreach drafts. Never sends.",
    )
    parser.add_argument("--prospects", required=True, type=Path, help="input CSV of real prospects")
    parser.add_argument("--config", required=True, type=Path, help="campaign config JSON")
    parser.add_argument("--out", type=Path, default=Path("out"), help="output directory")
    args = parser.parse_args(argv)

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
    print(BANNER.rstrip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
