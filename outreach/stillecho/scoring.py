"""Prospect scoring.

The rubric lives in config, not in code, so tuning weights is an edit to a JSON
file rather than a commit. Every signal that fires is recorded on the result,
so a score can always be explained rather than just asserted.
"""

from __future__ import annotations

from typing import Any

from .model import Prospect, ScoredProspect, SignalHit

# Placeholder weights. These are a starting point, not a calibrated rubric —
# replace them in config.json once real reply-rate data exists.
DEFAULT_RUBRIC: dict[str, Any] = {
    "signals": {
        "industry_match": {
            "points": 30,
            "values": [],
            "detail": "industry is a target vertical",
        },
        "size_band": {
            "points": 25,
            "min_employees": 10,
            "max_employees": 500,
            "detail": "headcount inside the target band",
        },
        "tech_match": {
            "points": 20,
            "values": [],
            "detail": "runs a tool we integrate with",
        },
        "named_contact": {
            "points": 15,
            "detail": "list has a real human, not a role inbox",
        },
        "decision_maker": {
            "points": 10,
            "titles": ["founder", "ceo", "cto", "head", "director", "vp", "owner"],
            "detail": "contact can say yes without a committee",
        },
    },
    "tiers": {"hot": 70, "warm": 45, "cool": 0},
}

ROLE_INBOX_PREFIXES = ("info", "hello", "contact", "support", "admin", "sales", "team", "office")


def _tier_for(score: float, tiers: dict[str, float]) -> str:
    for name, floor in sorted(tiers.items(), key=lambda kv: kv[1], reverse=True):
        if score >= floor:
            return name
    return "cool"


def score_prospect(prospect: Prospect, rubric: dict[str, Any] | None = None) -> ScoredProspect:
    rubric = rubric or DEFAULT_RUBRIC
    signals = rubric.get("signals", {})
    hits: list[SignalHit] = []

    def fire(name: str, cfg: dict[str, Any], detail: str | None = None) -> None:
        points = float(cfg.get("points", 0))
        if points:
            hits.append(SignalHit(name, points, detail or cfg.get("detail", "")))

    cfg = signals.get("industry_match")
    if cfg and prospect.industry:
        targets = [str(v).lower() for v in cfg.get("values", [])]
        if any(t in prospect.industry for t in targets):
            fire("industry_match", cfg, f"industry={prospect.industry}")

    cfg = signals.get("size_band")
    if cfg and prospect.employee_count is not None:
        low = cfg.get("min_employees", 0)
        high = cfg.get("max_employees", 10**9)
        if low <= prospect.employee_count <= high:
            fire("size_band", cfg, f"{prospect.employee_count} employees")

    cfg = signals.get("tech_match")
    if cfg and prospect.tech_stack:
        targets = {str(v).lower() for v in cfg.get("values", [])}
        overlap = sorted(targets & set(prospect.tech_stack))
        if overlap:
            fire("tech_match", cfg, ", ".join(overlap))

    cfg = signals.get("named_contact")
    if cfg and prospect.first_name:
        local = prospect.contact_email.split("@", 1)[0].lower()
        if not local.startswith(ROLE_INBOX_PREFIXES):
            fire("named_contact", cfg, prospect.first_name)

    cfg = signals.get("decision_maker")
    if cfg and prospect.role:
        role = prospect.role.lower()
        matched = [t for t in cfg.get("titles", []) if t in role]
        if matched:
            fire("decision_maker", cfg, prospect.role)

    total = sum(h.points for h in hits)
    return ScoredProspect(
        prospect=prospect,
        score=total,
        tier=_tier_for(total, rubric.get("tiers", DEFAULT_RUBRIC["tiers"])),
        hits=tuple(hits),
    )


def score_all(prospects: list[Prospect], rubric: dict[str, Any] | None = None) -> list[ScoredProspect]:
    """Score and rank. Ties break on company name so output ordering is stable."""
    scored = [score_prospect(p, rubric) for p in prospects]
    scored.sort(key=lambda s: (-s.score, s.prospect.company.lower()))
    return scored
