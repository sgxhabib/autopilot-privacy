"""Turn a raw export into the prospect schema.

Handles the two shapes a real lead source arrives in: a Google Places API
response, or a CSV from a licence registry or data provider whose column names
are anybody's guess.

The one thing this module will not do is invent a contact. Sourcing reliably
yields a company, an address and a phone; it rarely yields the owner's email
address. Records without one are kept and routed to a separate file for manual
enrichment rather than being dropped (they're real businesses) or given a
guessed address like `info@`(that's a fabricated contact wearing a convincing
hat, and it poisons the reply-rate data the rubric is meant to learn from).
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urlparse

# Header aliases seen in the wild. Compared after lowercasing and stripping
# non-alphanumerics, so "Business Name" and "business_name" both land.
COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "company": ("company", "companyname", "businessname", "name", "dba", "business", "legalname", "entityname"),
    "contact_name": ("contactname", "contact", "owner", "ownername", "principal", "qualifyingparty", "qp", "fullname"),
    "role": ("role", "title", "position", "jobtitle"),
    "contact_email": ("contactemail", "email", "emailaddress", "e-mail", "owneremail"),
    "phone": ("phone", "phonenumber", "telephone", "businessphone", "primaryphone", "mobile", "tel"),
    "website": ("website", "url", "web", "site", "domain", "homepage"),
    "address": ("address", "streetaddress", "address1", "fulladdress", "formattedaddress", "mailingaddress"),
    "city": ("city", "town", "locality", "mailingcity"),
    "state": ("state", "st", "province", "region", "mailingstate"),
    "industry": ("industry", "category", "type", "businesstype", "classification", "licenseclass", "trade"),
    "employee_count": ("employeecount", "employees", "headcount", "staff", "size"),
    "tech_stack": ("techstack", "technology", "software", "tools"),
}

# "... , Mesa, AZ 85201, USA" → city "Mesa", state "AZ"
_STATE_ZIP = re.compile(r"^([A-Za-z]{2})\s+\d{5}(?:-\d{4})?$")
_COUNTRY_SUFFIX = {"usa", "us", "united states", "united states of america"}


def _norm_header(header: str) -> str:
    return re.sub(r"[^a-z0-9]", "", header.strip().lower())


def build_mapping(headers: list[str]) -> dict[str, str]:
    """Map source headers onto schema fields. Unrecognised columns are ignored."""
    mapping: dict[str, str] = {}
    for header in headers:
        normalised = _norm_header(header)
        for field_name, aliases in COLUMN_ALIASES.items():
            if normalised in aliases and field_name not in mapping.values():
                mapping[header] = field_name
                break
    return mapping


def parse_us_address(address: str) -> tuple[str, str]:
    """Pull (city, state) out of a formatted US address. Returns ("", "") if unsure.

    Guessing wrong here is expensive: city and state drive the heaviest signal
    in the rubric, so an unparseable address yields blanks — which score zero —
    rather than a plausible-looking mistake.
    """
    if not address:
        return "", ""

    parts = [p.strip() for p in address.split(",") if p.strip()]
    while parts and parts[-1].lower() in _COUNTRY_SUFFIX:
        parts.pop()

    if len(parts) < 2:
        return "", ""

    match = _STATE_ZIP.match(parts[-1])
    if match:
        return parts[-2], match.group(1).upper()

    # Some exports omit the ZIP: "..., Mesa, AZ"
    if len(parts[-1]) == 2 and parts[-1].isalpha():
        return parts[-2], parts[-1].upper()

    return "", ""


def domain_of(website: str) -> str:
    if not website:
        return ""
    parsed = urlparse(website if "://" in website else f"https://{website}")
    return parsed.netloc.lower().removeprefix("www.")


@dataclass
class RawRecord:
    company: str = ""
    contact_name: str = ""
    role: str = ""
    contact_email: str = ""
    phone: str = ""
    website: str = ""
    city: str = ""
    state: str = ""
    industry: str = ""
    employee_count: str = ""
    tech_stack: str = ""
    signal_notes: str = ""
    source: str = ""

    def key(self) -> str:
        """Identity for dedupe: domain if there is one, else company + city."""
        domain = domain_of(self.website)
        if domain:
            return f"d:{domain}"
        return f"n:{self.company.strip().lower()}|{self.city.strip().lower()}"


@dataclass
class ImportReport:
    read: int = 0
    ready: int = 0
    needs_email: int = 0
    duplicates: int = 0
    suppressed: int = 0
    unmapped_columns: list[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            f"read            {self.read}",
            f"ready to draft  {self.ready}",
            f"needs an email  {self.needs_email}",
            f"duplicates      {self.duplicates}",
            f"suppressed      {self.suppressed}",
        ]
        if self.unmapped_columns:
            lines.append("ignored columns " + ", ".join(sorted(self.unmapped_columns)))
        return "\n".join(lines)


def from_places_json(path: Path, source_label: str) -> list[RawRecord]:
    """Read a Google Places API response (`places` or `results` array)."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        entries = payload.get("places") or payload.get("results") or []
    else:
        entries = payload

    records = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = entry.get("displayName", {}).get("text") if isinstance(entry.get("displayName"), dict) else None
        address = entry.get("formattedAddress") or entry.get("formatted_address") or ""
        city, state = parse_us_address(address)
        records.append(
            RawRecord(
                company=name or entry.get("name") or "",
                phone=entry.get("nationalPhoneNumber") or entry.get("formatted_phone_number") or "",
                website=entry.get("websiteUri") or entry.get("website") or "",
                city=city,
                state=state,
                signal_notes=address,
                source=source_label,
            )
        )
    return records


def from_csv(path: Path, source_label: str, report: ImportReport) -> list[RawRecord]:
    """Read an arbitrary CSV, mapping whatever headers it happens to use."""
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        headers = reader.fieldnames or []
        mapping = build_mapping(headers)
        report.unmapped_columns = [h for h in headers if h not in mapping and h.strip()]

        records = []
        for row in reader:
            rec = RawRecord(source=source_label)
            address = ""
            for header, field_name in mapping.items():
                value = (row.get(header) or "").strip()
                if not value:
                    continue
                if field_name == "address":
                    address = value
                else:
                    setattr(rec, field_name, value)
            if address and not (rec.city and rec.state):
                rec.city, rec.state = parse_us_address(address)
                rec.signal_notes = rec.signal_notes or address
            if rec.company:
                records.append(rec)
        return records


CONSTANT_FIELDS = ("industry", "city", "state", "role", "tech_stack", "employee_count")


def parse_constants(pairs: list[str]) -> dict[str, str]:
    """Parse `--set field=value` arguments.

    Restricted to descriptive fields. Identity — company, email, phone, website —
    can never be stamped on in bulk: that would be inventing the same contact for
    every row, which is the one thing this tool must not do.
    """
    constants: dict[str, str] = {}
    for pair in pairs:
        field_name, _, value = pair.partition("=")
        field_name = field_name.strip().lower()
        if not _ or not value.strip():
            raise ValueError(f"--set expects FIELD=VALUE, got {pair!r}")
        if field_name not in CONSTANT_FIELDS:
            raise ValueError(
                f"--set cannot fill {field_name!r}; allowed fields: {', '.join(CONSTANT_FIELDS)}"
            )
        constants[field_name] = value.strip()
    return constants


def apply_constants(records: list[RawRecord], constants: dict[str, str]) -> None:
    """Fill constants only where the source left a blank — real data always wins."""
    for rec in records:
        for field_name, value in constants.items():
            if not getattr(rec, field_name, ""):
                setattr(rec, field_name, value)


def load_suppression(paths: list[Path]) -> set[str]:
    """Keys already contacted, so a second run doesn't mail the same shop twice."""
    keys: set[str] = set()
    for path in paths:
        with path.open(newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                lowered = {_norm_header(k): (v or "").strip() for k, v in row.items() if k}
                email = lowered.get("contactemail") or lowered.get("email") or ""
                website = lowered.get("website") or ""
                company = lowered.get("company") or ""
                city = lowered.get("city") or ""
                if email:
                    keys.add(f"e:{email.lower()}")
                domain = domain_of(website)
                if domain:
                    keys.add(f"d:{domain}")
                if company:
                    keys.add(f"n:{company.lower()}|{city.lower()}")
    return keys


FIELDNAMES = [
    "company", "contact_name", "contact_email", "role", "phone", "website",
    "industry", "city", "state", "employee_count", "tech_stack", "signal_notes", "source",
]


def normalise(
    records: list[RawRecord], suppression: set[str], report: ImportReport
) -> tuple[list[dict], list[dict]]:
    """Split records into ready-to-draft and needs-an-email, deduping as we go."""
    seen: set[str] = set()
    ready: list[dict] = []
    pending: list[dict] = []

    report.read = len(records)
    for rec in records:
        key = rec.key()
        email_key = f"e:{rec.contact_email.lower()}" if rec.contact_email else ""

        if key in suppression or (email_key and email_key in suppression):
            report.suppressed += 1
            continue
        if key in seen or (email_key and email_key in seen):
            report.duplicates += 1
            continue
        seen.add(key)
        if email_key:
            seen.add(email_key)

        row = {k: v for k, v in asdict(rec).items() if k in FIELDNAMES}
        if rec.contact_email:
            ready.append(row)
        else:
            pending.append(row)

    report.ready = len(ready)
    report.needs_email = len(pending)
    return ready, pending


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDNAMES)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in FIELDNAMES})
