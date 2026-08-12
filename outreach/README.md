# Stillecho outreach layer

Lead generation that lives **outside** Polsia. It imports a real prospect list,
scores it, and renders one draft email per prospect whose call to action is a
UTM-tagged link into your Polsia-hosted site. You send the drafts by hand.
Polsia's automation takes over once the prospect clicks.

The split matters: Polsia's automated sending is currently broken, so this tool
deliberately owns only the part before the click. It has no mail transport and
no Polsia API client, so there is nothing here that can send on your behalf or
sidestep Polsia's credit metering.

## Run it

No dependencies — Python 3.11 standard library only.

```bash
cd outreach
cp config.example.json config.json     # then fill in the REPLACE-ME values
python3 -m stillecho \
  --prospects your-list.csv \
  --config config.json \
  --out out/
```

Output:

- `out/scored.csv` — every prospect, ranked, with a plain-English rationale per score
- `out/drafts/NNN-tier-name.txt` — one draft per prospect above `min_tier`

Run the tests with `python3 -m unittest discover -s tests -t .`.

## Configuration

Everything campaign-specific lives in `config.json`, which is gitignored. Copy
`config.example.json` and fill in:

| Key | What it does |
|---|---|
| `polsia_site_url` | Your Polsia site. The link target. **Required.** |
| `demo_path` | Path appended to the site URL. Defaults to `/demo`. |
| `campaign` | Becomes `utm_campaign`. Change it per send so attribution stays separable. |
| `sender_name` | Signature line. |
| `min_tier` | Drafts are only rendered at or above this tier. |
| `subject_template` / `body_template` | Copy. See placeholders below. |
| `rubric` | Signal weights and tier thresholds. |

Template placeholders: `{first_name}`, `{company}`, `{role}`, `{industry}`,
`{website}`, `{signal_notes}`, `{demo_link}`, `{sender_name}`.

## Input format

CSV with a header row. `company` and `contact_email` are required on every row;
everything else is optional and simply scores lower when absent. See
`prospects.example.csv`.

```
company,contact_name,contact_email,role,website,industry,employee_count,tech_stack,signal_notes,source
```

`tech_stack` is `;`-separated. Duplicate email addresses are dropped with the
first occurrence kept.

## Scoring rubric

The rubric is data, not code — tune weights in `config.json` without touching
Python. Defaults:

| Signal | Points | Fires when |
|---|---|---|
| `industry_match` | 30 | `industry` contains one of your target verticals |
| `size_band` | 25 | `employee_count` falls inside the configured band |
| `tech_match` | 20 | `tech_stack` overlaps your configured tools |
| `named_contact` | 15 | There's a real human, not a role inbox (`info@`, `sales@`, …) |
| `decision_maker` | 10 | `role` contains a decision-making title |

Tiers: `hot` ≥ 70, `warm` ≥ 45, `cool` below that.

**These weights are a starting point, not a calibrated rubric.** They encode a
guess about what predicts a reply. Re-weight them once you have real reply-rate
data. Every score carries its own breakdown in `scored.csv` so you can check
whether a signal is actually earning its points.

## Guardrails

These are enforced by the code and covered by tests, not just documented:

- **Nothing is ever sent.** No `smtplib`, no HTTP client, no Polsia API calls
  anywhere in the package — there's a test that fails the build if one appears.
  The pipeline's last act is writing a file.
- **Polsia's credits are not bypassed.** This tool doesn't touch Polsia at all.
  It produces a link; the prospect's click is what hands off.
- **No fabricated prospects.** Every prospect comes from your CSV. Rows missing
  a company or a valid email are rejected and reported, never repaired or
  filled in. First names are never guessed from email local-parts.
- **No half-merged drafts.** A template referencing a field a row left blank
  raises, and that prospect is flagged in the `needs manual` list rather than
  being emailed "Hi ,".

## What this does not do

Real sending. That stays manual, through your inbox or by pasting into Polsia.
Automating it here would just be routing around Polsia's broken sender, which
is Polsia's problem to fix — and doing so would put an unmetered send path in
your repo.
