# Prompt for Polsia: add lead capture to /demo

Paste the block below into Polsia. It asks for the smallest change that closes
the attribution gap described in `../README.md` — the `/demo` page is currently
a view-only walkthrough whose only conversion path is a `mailto:` link, so a
prospect who watches it and leaves is invisible.

The ask deliberately reuses the existing `/leads` inbox rather than introducing
a second place leads can live.

---

## The prompt

> On the Stillecho site, the `/demo` page is currently a view-only scripted
> walkthrough. The only way a visitor can convert is the
> `mailto:stillecho@polsia.app` link, so anyone who watches the demo and closes
> the tab is lost. I'm sending cold outreach that drives HVAC owners to this
> page, and right now I can't tell who showed up. Please add lead capture.
>
> **1. Add a capture step at the end of the demo.**
> When the walkthrough finishes, show a short form in place of (or directly
> below) the replay button. Keep it to three fields — this audience is
> owner-operators on a phone, and every extra field costs conversions:
>
> - Name (required)
> - Shop / company name (required)
> - Mobile number (required, validated as a US number)
> - Email (optional)
>
> Also put a persistent, low-key "Get this for my shop" button in the demo
> header that jumps to the same form, so someone who's already convinced at the
> 30-second mark doesn't have to sit through the rest.
>
> **2. Send submissions to the existing `/leads` inbox.**
> Do not create a new storage location or a separate notification path. A demo
> submission should appear as a row in the same inbox, with status `New`, so
> demo leads and after-hours call leads are worked from one place. Add a
> `source` field on the lead record set to `demo` so the two can be told apart.
>
> **3. Persist the UTM parameters with the lead. This is the important part.**
> My outreach links arrive carrying query parameters like:
>
> ```
> /demo?utm_source=email&utm_medium=outreach&utm_campaign=phx-hvac-2026-08&utm_content=example-air-llc
> ```
>
> Read `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, and
> `utm_term` from the URL on page load, hold them for the session (they must
> survive the visitor navigating within the demo), and store all five on the
> lead record when the form is submitted. Store empty strings when absent —
> don't drop the lead and don't invent values.
>
> `utm_content` carries the company slug of the shop I emailed, so this is what
> lets me tie a submitted lead back to a specific outreach email. Show
> `utm_campaign` and `utm_content` as columns in the `/leads` inbox.
>
> **4. Consent language on the phone field.**
> Since Stillecho texts people, I need explicit opt-in before I text a prospect
> who submits this form. Add an unchecked-by-default checkbox reading:
>
> > I agree to receive text messages from Stillecho about this request. Message
> > and data rates may apply. Reply STOP to opt out.
>
> The form must not submit unless it's checked. Store the consent value and the
> submission timestamp on the lead record.
>
> **5. Confirmation state.**
> After a successful submit, replace the form with a short confirmation telling
> them what happens next and by when — not a generic "thanks". Something like
> "Got it. I'll text you within one business day." Keep the `mailto:` link
> visible for anyone who'd rather email.
>
> **6. Don't break what's there.**
> The walkthrough itself, the `/leads` inbox and its existing rows, the
> navigation, and the existing `mailto:` CTAs should all keep working exactly as
> they do now. The demo must stay watchable without submitting anything — the
> form is an exit, not a gate. Do not put the form in front of the demo.
>
> **When you're done, confirm these specifically:**
> - Visiting `/demo` with the UTM query string above, completing the demo, and
>   submitting the form produces a lead in `/leads` showing
>   `utm_campaign=phx-hvac-2026-08` and `utm_content=example-air-llc`.
> - Visiting `/demo` with no query string at all still submits successfully,
>   with empty UTM values.
> - The form refuses to submit with the consent box unchecked.
> - The demo still plays start to finish without touching the form.

---

## Optional follow-up, once the above works

Worth a separate request rather than bundling it in — it's a bigger build and
probably has telephony cost attached:

> Let a visitor enter their own shop's after-hours number and have Stillecho
> place a real text-back to their phone, so they experience the product on their
> own line instead of watching a scripted version of it.

For this product that's a far stronger close than any walkthrough — but it needs
rate limiting and abuse protection (someone will type in a number that isn't
theirs), so it shouldn't ride along with a form change.

## After Polsia ships it

Nothing in the outreach tool needs to change — it already emits all five UTM
parameters, and `utm_content` is already the company slug. What changes is that
a click starts producing a row you can work, so the copy in `config.json` can
shift from "reply to me" toward "watch this," and `min_tier` can be loosened to
put the demo in front of more of the list.
