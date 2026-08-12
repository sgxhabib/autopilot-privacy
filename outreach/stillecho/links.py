"""Builds the tracked hand-off link into the Polsia-hosted site.

This is the seam between the two systems. Everything upstream of the click is
ours; everything downstream is Polsia's automation. The UTM parameters are the
only way to attribute a Polsia-side conversion back to a campaign, so they are
built here rather than hand-typed into templates.
"""

from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from .model import Prospect

# Kept short and opaque-ish so the URL doesn't read as a mail-merge artifact.
CONTENT_MAX = 40


def _slug(value: str) -> str:
    out = [c.lower() if c.isalnum() else "-" for c in value.strip()]
    slug = "".join(out)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")[:CONTENT_MAX]


def demo_url(
    prospect: Prospect,
    *,
    base_url: str,
    path: str = "/demo",
    campaign: str,
    source: str = "email",
    medium: str = "outreach",
    term: str = "",
) -> str:
    """Return the prospect-specific `/demo` URL with UTM parameters attached.

    Existing query parameters on `base_url` are preserved; UTM keys we own win
    on conflict so a stray `?utm_source=` in the configured base can't silently
    misattribute an entire campaign.
    """
    if not base_url:
        raise ValueError("base_url is required — set polsia_site_url in config")

    parsed = urlparse(base_url if "://" in base_url else f"https://{base_url}")
    if not parsed.netloc:
        raise ValueError(f"base_url {base_url!r} has no host")

    merged_path = parsed.path.rstrip("/") + "/" + path.strip("/") if path.strip("/") else parsed.path

    params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    params.update(
        {
            "utm_source": source,
            "utm_medium": medium,
            "utm_campaign": campaign,
            "utm_content": _slug(prospect.company) or "prospect",
        }
    )
    if term:
        params["utm_term"] = _slug(term)

    return urlunparse(
        (parsed.scheme or "https", parsed.netloc, merged_path or "/", "", urlencode(params), "")
    )
