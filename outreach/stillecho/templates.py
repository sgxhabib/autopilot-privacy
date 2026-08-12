"""Draft rendering.

Renders a plain-text email body per prospect. Placeholders are filled only from
imported fields — a template referencing a field the row didn't supply raises
rather than emitting a half-merged "Hi ," greeting into a real send.
"""

from __future__ import annotations

import string
from dataclasses import dataclass

from .model import ScoredProspect


class TemplateError(ValueError):
    pass


@dataclass(frozen=True)
class Draft:
    to: str
    subject: str
    body: str
    tier: str
    score: float
    demo_link: str

    def as_text(self) -> str:
        return (
            f"To: {self.to}\n"
            f"Subject: {self.subject}\n"
            f"X-Stillecho-Tier: {self.tier}\n"
            f"X-Stillecho-Score: {self.score:g}\n"
            f"X-Stillecho-Demo-Link: {self.demo_link}\n"
            f"\n{self.body}\n"
        )


class _StrictFormatter(string.Formatter):
    """Formatter that refuses to substitute an empty or missing value."""

    def get_value(self, key, args, kwargs):  # type: ignore[override]
        if isinstance(key, str):
            if key not in kwargs:
                raise TemplateError(f"template references unknown field {{{key}}}")
            value = kwargs[key]
            if value in ("", None):
                raise TemplateError(f"template needs {{{key}}} but the imported row left it blank")
            return value
        return super().get_value(key, args, kwargs)


_FORMATTER = _StrictFormatter()


def render(
    scored: ScoredProspect,
    *,
    subject_template: str,
    body_template: str,
    demo_link: str,
    sender_name: str,
) -> Draft:
    p = scored.prospect
    fields = {
        "first_name": p.first_name,
        "company": p.company,
        "role": p.role,
        "industry": p.industry,
        "website": p.website,
        "signal_notes": p.signal_notes,
        "demo_link": demo_link,
        "sender_name": sender_name,
    }

    return Draft(
        to=p.contact_email,
        subject=_FORMATTER.vformat(subject_template, (), fields),
        body=_FORMATTER.vformat(body_template, (), fields),
        tier=scored.tier,
        score=scored.score,
        demo_link=demo_link,
    )
