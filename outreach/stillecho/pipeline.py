"""CSV in → scored prospects → draft files on disk.

The pipeline stops at the filesystem. It has no network client and no mail
transport; handing drafts to a person is the last step it performs.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .links import demo_url
from .model import Prospect, ScoredProspect, SourceError
from .scoring import DEFAULT_RUBRIC, score_all
from .templates import Draft, TemplateError, render


@dataclass
class RunReport:
    imported: int = 0
    scored: int = 0
    drafted: int = 0
    rejected: list[str] = None  # type: ignore[assignment]
    needs_manual: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.rejected = self.rejected or []
        self.needs_manual = self.needs_manual or []

    def summary(self) -> str:
        lines = [
            f"imported     {self.imported}",
            f"scored       {self.scored}",
            f"drafts wrote {self.drafted}",
        ]
        if self.needs_manual:
            lines.append(f"needs manual {len(self.needs_manual)}")
            lines += [f"  · {r}" for r in self.needs_manual]
        if self.rejected:
            lines.append(f"rejected     {len(self.rejected)}")
            lines += [f"  · {r}" for r in self.rejected]
        return "\n".join(lines)


def load_config(path: Path) -> dict[str, Any]:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    required = (
        "polsia_site_url",
        "campaign",
        "sender_name",
        "subject_template",
        "body_template",
        # Commercial mail must carry a real postal address and a working
        # opt-out, so drafts are not renderable without them.
        "postal_address",
        "optout_line",
    )
    for key in required:
        if not cfg.get(key):
            raise ValueError(f"config is missing required key: {key}")
    cfg.setdefault("rubric", DEFAULT_RUBRIC)
    cfg.setdefault("demo_path", "/demo")
    cfg.setdefault("min_tier", "cool")
    return cfg


def import_prospects(csv_path: Path, report: RunReport) -> list[Prospect]:
    """Read the list. Bad rows are reported and dropped, never repaired."""
    prospects: list[Prospect] = []
    seen: set[str] = set()

    with csv_path.open(newline="", encoding="utf-8-sig") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=2):  # row 1 is the header
            try:
                p = Prospect.from_row(row, row_number=i)
            except SourceError as exc:
                report.rejected.append(str(exc))
                continue
            key = p.contact_email.lower()
            if key in seen:
                report.rejected.append(f"row {i}: duplicate address {p.contact_email}, kept the first")
                continue
            seen.add(key)
            prospects.append(p)

    report.imported = len(prospects)
    return prospects


def _tier_rank(tier: str, tiers: dict[str, float]) -> float:
    return float(tiers.get(tier, 0))


def build_drafts(
    scored: list[ScoredProspect], cfg: dict[str, Any], report: RunReport
) -> list[Draft]:
    tiers = cfg["rubric"].get("tiers", DEFAULT_RUBRIC["tiers"])
    floor = _tier_rank(cfg["min_tier"], tiers)
    drafts: list[Draft] = []

    for s in scored:
        if _tier_rank(s.tier, tiers) < floor:
            continue
        link = demo_url(
            s.prospect,
            base_url=cfg["polsia_site_url"],
            path=cfg["demo_path"],
            campaign=cfg["campaign"],
        )
        # A hand-built list is mostly role inboxes with no contact name. Rather
        # than skip all of them, fall back to copy that doesn't greet anyone by
        # name — still never a half-merged "Hi ,".
        subject_template = cfg["subject_template"]
        body_template = cfg["body_template"]
        if not s.prospect.first_name and cfg.get("body_template_no_name"):
            body_template = cfg["body_template_no_name"]
            subject_template = cfg.get("subject_template_no_name", subject_template)

        try:
            drafts.append(
                render(
                    s,
                    subject_template=subject_template,
                    body_template=body_template,
                    demo_link=link,
                    sender_name=cfg["sender_name"],
                    postal_address=cfg["postal_address"],
                    optout_line=cfg["optout_line"],
                )
            )
        except TemplateError as exc:
            # A gap in the source data, not a crash. Flag it for a human.
            report.needs_manual.append(f"{s.prospect.company} <{s.prospect.contact_email}>: {exc}")

    return drafts


def write_outputs(
    scored: list[ScoredProspect], drafts: list[Draft], out_dir: Path, report: RunReport
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    drafts_dir = out_dir / "drafts"
    drafts_dir.mkdir(exist_ok=True)

    with (out_dir / "scored.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["score", "tier", "company", "contact_name", "contact_email", "role", "rationale"])
        for s in scored:
            p = s.prospect
            w.writerow(
                [f"{s.score:g}", s.tier, p.company, p.contact_name, p.contact_email, p.role, s.rationale]
            )

    for i, d in enumerate(drafts, start=1):
        stem = "".join(c if c.isalnum() else "-" for c in d.to.split("@")[0])[:40]
        (drafts_dir / f"{i:03d}-{d.tier}-{stem}.txt").write_text(d.as_text(), encoding="utf-8")

    report.drafted = len(drafts)


def run(csv_path: Path, config_path: Path, out_dir: Path) -> RunReport:
    cfg = load_config(config_path)
    report = RunReport()

    prospects = import_prospects(csv_path, report)
    scored = score_all(prospects, cfg["rubric"])
    report.scored = len(scored)

    drafts = build_drafts(scored, cfg, report)
    write_outputs(scored, drafts, out_dir, report)
    return report
