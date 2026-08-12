"""Stillecho outreach layer.

Sits outside Polsia. Imports a real prospect list, scores it, and renders
drafts whose call to action is a UTM-tagged link into the Polsia-hosted site.
Sending is manual by design — this package contains no mail transport.
"""

from .links import demo_url
from .model import Prospect, ScoredProspect, SourceError
from .scoring import score_all, score_prospect
from .templates import Draft, render

__all__ = [
    "Prospect",
    "ScoredProspect",
    "SourceError",
    "Draft",
    "demo_url",
    "render",
    "score_all",
    "score_prospect",
]
