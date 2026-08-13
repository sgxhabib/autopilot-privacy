"""Core data model.

Every prospect in this system originates from an imported file. Nothing here
generates a company, a person, or an email address, and `Prospect.from_row`
rejects any row that does not carry its own identity fields.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s.]+\.[^@\s]+$")

# Fields a row must supply itself. There is no default for any of them.
REQUIRED_FIELDS = ("company", "contact_email")


class SourceError(ValueError):
    """Raised when an imported row cannot stand on its own."""


@dataclass(frozen=True)
class Prospect:
    """One imported prospect. Fields mirror the input columns 1:1."""

    company: str
    contact_email: str
    contact_name: str = ""
    role: str = ""
    phone: str = ""
    website: str = ""
    industry: str = ""
    city: str = ""
    state: str = ""
    employee_count: int | None = None
    tech_stack: tuple[str, ...] = ()
    signal_notes: str = ""
    source: str = ""

    @property
    def first_name(self) -> str:
        """First token of the contact name, or "" when the list didn't supply one.

        Deliberately not inferred from the email local-part: guessing a human's
        name from `j.smith@` produces confident-sounding errors in the greeting.
        """
        return self.contact_name.strip().split(" ")[0] if self.contact_name.strip() else ""

    @classmethod
    def from_row(cls, row: dict[str, Any], *, row_number: int) -> "Prospect":
        clean = {k.strip().lower(): (v.strip() if isinstance(v, str) else v) for k, v in row.items() if k}

        missing = [f for f in REQUIRED_FIELDS if not clean.get(f)]
        if missing:
            raise SourceError(f"row {row_number}: missing required field(s) {', '.join(missing)}")

        email = clean["contact_email"]
        if not EMAIL_RE.match(email):
            raise SourceError(f"row {row_number}: {email!r} is not a usable email address")

        raw_count = clean.get("employee_count") or ""
        try:
            employees = int(raw_count) if str(raw_count).strip() else None
        except ValueError:
            raise SourceError(f"row {row_number}: employee_count {raw_count!r} is not a number") from None

        stack = tuple(
            part.strip().lower()
            for part in str(clean.get("tech_stack") or "").replace("|", ";").split(";")
            if part.strip()
        )

        return cls(
            company=clean["company"],
            contact_email=email,
            contact_name=str(clean.get("contact_name") or ""),
            role=str(clean.get("role") or ""),
            phone=str(clean.get("phone") or ""),
            website=str(clean.get("website") or ""),
            industry=str(clean.get("industry") or "").lower(),
            city=str(clean.get("city") or "").lower(),
            state=str(clean.get("state") or "").lower(),
            employee_count=employees,
            tech_stack=stack,
            signal_notes=str(clean.get("signal_notes") or ""),
            source=str(clean.get("source") or ""),
        )


@dataclass(frozen=True)
class SignalHit:
    """One rubric signal that fired, kept for auditability."""

    name: str
    points: float
    detail: str


@dataclass(frozen=True)
class ScoredProspect:
    prospect: Prospect
    score: float
    tier: str
    hits: tuple[SignalHit, ...] = field(default=())

    @property
    def rationale(self) -> str:
        if not self.hits:
            return "no rubric signals fired"
        return "; ".join(f"{h.name} +{h.points:g} ({h.detail})" for h in self.hits)
