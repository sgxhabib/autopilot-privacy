# Prompt for Polsia: fix the location claims

The site currently states or implies that the business is physically in Phoenix.
It isn't. Phoenix is the *market*, served remotely.

This matters commercially, not just legally: owner-operators buy from people they
trust, and "where are you guys based?" is an early question in every one of these
conversations. An answer that contradicts the site's own footer kills the deal at
the moment of highest interest. Better to never make the claim.

**What stays.** Phoenix as the exclusive target market is true, valuable, and
should not be softened — "Phoenix HVAC only" is a positioning strength. So is
"five business days from kickoff to first live call", which is a delivery
commitment and doesn't require anyone to be in the same city.

**What goes.** Only the phrases asserting physical co-location.

---

## The prompt

> The Stillecho site currently implies the business is physically located in
> Phoenix. That isn't accurate — Phoenix is the market we serve, and we serve it
> remotely. Please correct the location claims without weakening the Phoenix
> market focus, which is accurate and which I want to keep prominent.
>
> **1. Footer.** It currently reads `stillecho@polsia.app · Phoenix, AZ`, which
> reads as a business address. Change the location line to describe the market
> served, not where we sit — for example `Serving Phoenix metro HVAC` or
> `Phoenix metro · remote setup`. Do the same for the
> `Phoenix, AZ · Plumbing vertical on the roadmap` line.
>
> **2. Replace "Phoenix-local onboarding" and "Phoenix-local setup."** These
> appear in the headline, the "How it works" section, and the "Local onboarding"
> section. "Local" implies someone drives to their shop. Replace with wording
> about the speed and the hands-on nature of setup, which are both true:
> "Five days to live, set up with you on a call" or similar. Rename the "Local
> onboarding" section heading accordingly.
>
> **3. Keep these exactly as they are** — they're accurate:
> - "Phoenix HVAC only · onboarding now"
> - "Five business days from kickoff to first live call"
> - "A real human configures your call-forwarding rules, after-hours and on-tech
>   schedule, escalation contacts, and the one-page dispatcher dashboard"
>
> **4. Update the "Does it work outside Phoenix?" FAQ answer** so the reason we're
> Phoenix-only is market focus rather than geography — we've tuned the intake
> questions, escalation rules, and dispatcher workflow around Phoenix HVAC, and
> we're not diluting that yet.
>
> **5. Add an honest answer to the obvious follow-up.** Add an FAQ entry along the
> lines of "Are you based in Phoenix?" answered plainly: the team works remotely,
> Phoenix HVAC is the only vertical we serve, setup happens on a scheduled call,
> and support runs on Phoenix hours. Don't bury it — a straight answer here builds
> more trust than the implication it replaces.
>
> Don't change anything else on the page: the demo, the `/leads` inbox, the
> comparison section, the safety section, and all existing CTAs should be
> untouched.

---

## Operational notes that follow from serving Phoenix remotely

**Arizona does not observe daylight saving time.** Phoenix is UTC−7 year-round.
So it lines up with Pacific time in summer and Mountain time in winter, and the
offset between your clock and your customers' shifts twice a year without
Phoenix changing anything. Anything time-of-day sensitive — send times, "we'll
text you within one business day", stated support hours — should be computed in
Phoenix time explicitly, not derived from your own local clock.

**The safety escalation path needs a human on Phoenix hours.** The site promises
that a gas smell or an electrical hazard reaches a person rather than the bot.
After-hours in Phoenix is the whole product, so that promise implies someone
reachable overnight Phoenix time. Worth deciding what actually happens on a 2am
MST escalation before the first customer is live — this is a claim on the site
today, and it's the one where being wrong is genuinely dangerous rather than
merely embarrassing.
