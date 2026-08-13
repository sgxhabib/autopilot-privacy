# Quickstart — from nothing to a sent email

Written for someone who hasn't used a terminal much. Every command is meant to
be copy-pasted exactly. About 30 minutes the first time, 5 minutes after that.

Nothing here costs money.

---

## Step 1 — Install Python

You need **Python 3.10 or newer**.

**Mac:** open **Terminal** (press `Cmd+Space`, type "terminal", hit Enter) and run:

```bash
python3 --version
```

If it prints `Python 3.10.x` or higher, you're done. If it says "command not
found", install it from <https://www.python.org/downloads/> and reopen Terminal.

**Windows:** open **PowerShell** (press the Start key, type "powershell", hit
Enter) and run:

```powershell
py --version
```

If it's missing, install from <https://www.python.org/downloads/>. **Tick the
box that says "Add Python to PATH"** during install — if you miss it, nothing
below will work. Then close and reopen PowerShell.

> **Windows note:** everywhere below says `python3`. On Windows type `py`
> instead. That's the only difference.

---

## Step 2 — Get the code onto your computer

The easy way, no git required:

1. Go to <https://github.com/sgxhabib/autopilot-privacy/tree/claude/stillecho-persistent-build-xgm9bm>
2. Click the green **Code** button → **Download ZIP**
3. Unzip it. You'll get a folder like `autopilot-privacy-claude-stillecho-persistent-build-xgm9bm`
4. Move that folder somewhere you'll find it again — your Desktop is fine

Now point your terminal at the `outreach` folder inside it. The easiest way:
type `cd ` (with a space), then **drag the `outreach` folder onto the terminal
window** and press Enter. It fills in the path for you.

Check you're in the right place:

```bash
python3 -m unittest discover -s tests -t .
```

You want to see `OK` at the bottom. If you see `Ran 45 tests ... OK`, everything
works. If you get "No module named stillecho", you're in the wrong folder — you
need to be *inside* `outreach`.

---

## Step 3 — Make your config file

Copy the example:

```bash
cp config.example.json config.json
```

On Windows PowerShell:

```powershell
Copy-Item config.example.json config.json
```

Now open `config.json` in any text editor (TextEdit, Notepad, VS Code) and
change **one** thing:

```json
"postal_address": "REPLACE-ME — a real mailing address you control",
```

Put a real mailing address there. This is legally required on commercial email
in the US. If you don't want your home address on it, a PO box or a virtual
mailbox works — that's the one thing here that might cost a few dollars.

Everything else is already filled in for the Phoenix HVAC campaign.

---

## Step 4 — Build your list

**This is the part the software can't do for you.** It will not invent
businesses, because made-up leads waste your time in a way that's hard to
notice until you've wasted a lot of it.

The free way to start: open `my-list-template.csv` in Excel, Numbers or Google
Sheets. Search Google Maps for "HVAC contractor Phoenix AZ" and fill in one row
per real shop you find. Twenty rows is plenty to start.

You need at minimum: **company** and **contact_email**. Everything else improves
the score but can be left blank.

Finding the owner's actual email is the slow part — check the shop's website
contact page, or their Facebook page. An `info@` address still works: those rows
get a version of the email that doesn't greet anyone by name. They just score
lower, because a named human replies far more often than a shared inbox. Get
names where you can, but don't stall on it.

Save it as a CSV called `my-list.csv` inside the `outreach` folder.

> If you'd rather not hand-build it, `python3 -m stillecho source` can normalise
> an export from Google Places or a data provider — see the README. But those
> either cost money or need an API key, so hand-building is the free start.

---

## Step 5 — Score the list and write the emails

```bash
python3 -m stillecho draft --prospects my-list.csv --config config.json --out out/
```

You'll see something like:

```
imported     20
scored       20
drafts wrote 14
```

Now **open the `out/drafts` folder and read them.** Every file is one email.
This is the most important step — you get one first impression per shop, and
your list is finite. Fix anything that reads like a robot wrote it.

Also open `out/scored.csv` in Excel. It shows every shop ranked, with the reason
for each score, so you can see whether the ranking matches your instinct.

---

## Step 6 — Practice send (sends nothing)

```bash
python3 -m stillecho send --drafts out/drafts --config config.json
```

This is a **dry run**. It tells you what it would do and sends nothing. There's
no way to accidentally send here — real delivery needs a flag you haven't typed
yet.

---

## Step 7 — Set up Gmail and send for real

Gmail won't accept your normal password from a program. You need an **App
Password**:

1. Go to <https://myaccount.google.com/security>
2. Turn on **2-Step Verification** if it isn't already
3. Search your Google account settings for **App passwords**
4. Create one, name it "stillecho", and copy the 16-character code

Now tell your terminal about it. **Mac:**

```bash
export STILLECHO_SMTP_USER="youremail@gmail.com"
export STILLECHO_SMTP_PASS="the16charcode"
```

**Windows PowerShell:**

```powershell
$env:STILLECHO_SMTP_USER="youremail@gmail.com"
$env:STILLECHO_SMTP_PASS="the16charcode"
```

These last until you close the terminal — you'll retype them next session. That
is deliberate: it keeps the password out of every file in this project.

Then send:

```bash
python3 -m stillecho send --drafts out/drafts --config config.json --confirm
```

`--confirm` is what makes it real. It sends up to 40, waits 20 seconds between
each, and records every address in `lists/sent.csv` so nobody ever gets the same
email twice.

---

## Step 8 — Handle replies (don't skip this)

When someone replies **STOP** or asks to be removed:

1. Open `lists/optouts.csv` (create it if it doesn't exist)
2. Give it a first line reading `email`
3. Add their address on its own line

They will never be mailed again. This is legally required, and it's the one
recurring job that can't be automated — the program can't read your inbox.

---

## When something goes wrong

| What you see | What it means |
|---|---|
| `No module named stillecho` | You're in the wrong folder. `cd` into `outreach`. |
| `config is missing required key: postal_address` | Step 3 — you didn't fill in the address. |
| `no postal address in the body` | You edited `config.json` after drafting. Re-run Step 5. |
| `missing credentials in the environment` | Step 7 — retype the two `export` lines. |
| `Username and Password not accepted` | You used your real Gmail password. You need an **App Password**. |
| `needs manual` in the draft output | That row has no contact name and no fallback copy is configured, so it was skipped rather than sending "Hi ,". The shipped config includes fallback copy, so you shouldn't see this. |
| `command not found: python3` | Windows: type `py` instead. Mac: reinstall Python. |

---

## The short version, once you've done it once

```bash
cd path/to/outreach
export STILLECHO_SMTP_USER="youremail@gmail.com"
export STILLECHO_SMTP_PASS="the16charcode"

python3 -m stillecho draft --prospects my-list.csv --config config.json --out out/
# read out/drafts, then:
python3 -m stillecho send --drafts out/drafts --config config.json --confirm
```
