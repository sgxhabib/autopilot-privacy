# Stillecho outreach layer

Lead generation that lives **outside** Polsia. It imports a real prospect list,
scores it, and renders one draft email per prospect whose call to action is a
UTM-tagged link into <https://stillecho.polsia.io/demo>. You send the drafts by
hand; the prospect's click is the hand-off.

The split matters: Polsia's automated sending is currently broken, so this tool
deliberately owns only the part before the click. It has no mail transport and
no Polsia API client, so there is nothing here that can send on your behalf or
sidestep Polsia's credit metering.

**Who this campaign targets:** owner-operators running small HVAC crews in the
Phoenix metro — the shops losing after-hours calls to voicemail. The shipped
rubric and copy encode that ICP. Selling something else means re-tuning both.

**Phoenix is the market, served remotely.** Two things follow. Arizona doesn't
observe daylight saving, so Phoenix is UTC−7 year-round — it matches Pacific in
summer and Mountain in winter, and the gap between your clock and your
prospects' moves twice a year. Compute send times in Phoenix time rather than
off your own clock. And see `docs/polsia-location-copy-prompt.md`: the site
currently claims a Phoenix address, which needs correcting before this outreach
drives traffic to it.

## Known gap: the demo page captures nothing

Worth being clear-eyed about, because it limits what "we just get the leads"
can mean today. `/demo` is a view-only scripted walkthrough — no form, no email
field, no phone capture. The only conversion path on the page is the
`mailto:stillecho@polsia.app` link.

So a prospect who watches the whole demo and closes the tab is invisible to you
beyond a UTM hit in whatever analytics the site has. There is no automated
follow-up waiting to pick them up.

Two consequences, both already reflected in this tool:

1. **`utm_content` carries the company slug**, so a demo view can at least be
   traced back to the shop you mailed.
2. **The shipped copy asks for a reply**, not just a click, because a reply is
   currently the only capture you control.

Closing the gap properly means putting a capture form on `/demo` — that's a
change inside Polsia, not something this tool should route around.

## Run it

No dependencies — Python 3.11 standard library only. Two commands, run in order.

### 1. `source` — turn a raw export into the prospect schema

```bash
cd outreach
python3 -m stillecho source \
  --input raw-export.csv \
  --label az-registry \
  --set industry=hvac \
  --suppress lists/already-contacted.csv \
  --out lists/
```

Accepts a Google Places API JSON response, or a CSV from a licence registry or
data provider with arbitrary column headers — `Business Name`, `Primary Phone`
and `Owner Name` all get mapped automatically, and unrecognised columns are
reported and ignored. Formatted addresses are parsed into `city` / `state`.

Two files come out, and the split is the point:

- `lists/prospects.csv` — has an email address, ready for step 2
- `lists/needs-email.csv` — **real businesses whose export carried no email**

Most sourcing lands in the second file. Registries and Places give you a
company, an address and a phone; getting from there to the owner's inbox is
manual or paid. Those rows are kept rather than dropped, and no address is ever
guessed for them — an invented `info@` would quietly poison the reply-rate data
the rubric is supposed to learn from.

`--set FIELD=VALUE` stamps a constant you already know onto rows the export left
blank, which matters because a registry pull has no `industry` column even
though you searched for HVAC contractors — without it, the 30-point industry
signal never fires for the whole import. It refuses to fill `company`,
`contact_email`, `phone` or `website`: stamping one contact across every row is
bulk fabrication.

`--suppress` takes any CSV with email, website or company columns — point it at
lists you've already mailed so a second pull doesn't contact the same shop
twice. Repeatable.

### 2. `draft` — score the list and write the emails

```bash
cp config.example.json config.json     # then adjust
python3 -m stillecho draft \
  --prospects lists/prospects.csv \
  --config config.json \
  --out out/
```

Output:

- `out/scored.csv` — every prospect, ranked, with a plain-English rationale per score
- `out/drafts/NNN-tier-name.txt` — one draft per prospect above `min_tier`

### 3. `send` — deliver the drafts

```bash
export STILLECHO_SMTP_USER="you@gmail.com"
export STILLECHO_SMTP_PASS="your-app-password"   # never goes in config.json

python3 -m stillecho send \
  --drafts out/drafts \
  --config config.json \
  --sent-log lists/sent.csv \
  --optouts lists/optouts.csv \
  --cap 40 --delay 20 \
  --confirm
```

**Dry run is the default.** Without `--confirm` it reports what it would do and
touches nothing — no mail, no log entry. Run it that way first, every time.

For Gmail you need an **App Password** (Google Account → Security → 2-Step
Verification → App passwords), not your normal password. It lives in the
environment; nothing in this repo writes a credential to disk.

Or run the whole chain with `./campaign.sh raw-export.csv` — see the script.

### Sending safely from a free mailbox

The defaults exist to keep a free Gmail alive, because losing that account
costs more than a slow campaign:

- `--cap 40` messages per run. Free Gmail allows roughly 500 recipients/day;
  staying well under it is what avoids being flagged.
- `--delay 20` seconds between messages, so a batch doesn't arrive as a burst.
- Every address sent to is appended to `sent.csv`, which is read *before* the
  next run — so re-running the same batch mails nobody twice. Point
  `stillecho source --suppress` at the same file to keep future pulls clean.
- `--optouts` is checked on every run, forever. When somebody replies STOP, add
  their address to that file and they can never be mailed again.

### Legal minimum for commercial email

`postal_address` and `optout_line` are **required in config** — drafts won't
render without them, and `send` refuses any draft whose body is missing either.

US commercial email has to carry a real postal address you control and a working
opt-out, and opt-outs must be honoured promptly. A reply-based opt-out ("Reply
STOP") is used here because it costs nothing to run — but it only counts if you
actually process the replies into `optouts.csv`. That part is on you, and it is
not optional.

Run the tests with `python3 -m unittest discover -s tests -t .`.

## Configuration

Everything campaign-specific lives in `config.json`, which is gitignored. Copy
`config.example.json` and fill in:

| Key | What it does |
|---|---|
| `polsia_site_url` | Your Polsia site — `https://stillecho.polsia.io`. **Required.** |
| `demo_path` | Path appended to the site URL. Defaults to `/demo`. |
| `campaign` | Becomes `utm_campaign`. Change it per send so attribution stays separable. |
| `sender_name` | Signature line. |
| `min_tier` | Drafts are only rendered at or above this tier. |
| `subject_template` / `body_template` | Copy. See placeholders below. |
| `rubric` | Signal weights and tier thresholds. |

Template placeholders: `{first_name}`, `{company}`, `{role}`, `{industry}`,
`{website}`, `{signal_notes}`, `{demo_link}`, `{sender_name}`.

Bump `campaign` on every send (it becomes `utm_campaign`) so one batch's demo
views stay separable from the next.

## Input format

CSV with a header row. `company` and `contact_email` are required on every row;
everything else is optional and simply scores lower when absent. See
`prospects.example.csv`.

```
company,contact_name,contact_email,role,website,industry,city,state,employee_count,tech_stack,signal_notes,source
```

`tech_stack` is `;`-separated. Duplicate email addresses are dropped with the
first occurrence kept.

## Scoring rubric

The rubric is data, not code — tune weights in `config.json` without touching
Python. Defaults:

| Signal | Points | Fires when |
|---|---|---|
| `geo_match` | 40 | `city` matches a Phoenix-metro name, or `state` is AZ |
| `industry_match` | 30 | `industry` contains one of your target verticals |
| `size_band` | 15 | `employee_count` is 2–25 — small enough that the owner still answers the phone |
| `decision_maker` | 15 | `role` contains a decision-making title (`owner`, `founder`, …) |
| `named_contact` | 10 | There's a real human, not a role inbox (`info@`, `sales@`, …) |
| `tech_match` | 10 | `tech_stack` overlaps a dispatch tool you can book into |

Tiers: `hot` ≥ 90, `warm` ≥ 50, `cool` below that.

`city` is matched loosely, so `phoenix` also catches "North Phoenix". `state` is
matched **exactly** — a substring test would fire `az` on "Azusa, CA".

**Geography is deliberately decisive.** Onboarding is local and five days
on-site, so a shop outside the service area shouldn't outrank one inside it no
matter how good it looks otherwise. The weights enforce that arithmetically: a
non-local prospect with *every* other signal firing reaches 80, which is below
the 90 floor for `hot`. If you change any weight, keep that property — there's
a test (`test_out_of_area_cannot_reach_hot`) that fails if you break it.

**These weights are a starting point, not a calibrated rubric.** They encode a
guess about what predicts a reply. Re-weight them once you have real reply-rate
data. Every score carries its own breakdown in `scored.csv` so you can check
whether a signal is actually earning its points — `tech_match` in particular is
a coin-flip, since a shop with no dispatch software may well need this more.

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
