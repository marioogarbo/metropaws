# Pet Wellness Readiness Check

**Status:** built on `feature/wellness-readiness-check`, not yet deployed.
**Deadline:** live on `www.metropaws.ph` before **2026-09-24**, when MetroPaws
exhibits at the World Pet Expo (Sep 24-27).
**Owns:** `/wellness-check`, `/admin/wellness-checks`, the `wellness_checks`
table, and `GET /admin/exports/wellness-checks.xlsx`.

Romy sent a standalone HTML/CSS/JS prototype plus an Express stub on 2026-09-11
and asked for two things: the checker live on the website before the expo, and
an Excel export so the team can consolidate the results. Nothing in the
prototype persisted anywhere, so the consolidation had nowhere to read from.

## Decisions Mario made, 2026-09-12

| Decision | Call |
| --- | --- |
| Discoverability | Out of the nav and the footer. The site-wide **announcement bar is repointed from Founding 50 to the check** and is its only on-site entry point. |
| Storage without consent | **Store everything, contact details included.** |
| Expo mode | Visitors' own phones via a printed QR. No kiosk or idle-reset behaviour. |
| Required fields | **Everything except the spending estimate.** Pet name, pet type, all eight answers, pet parent name, and one contact channel. |

**Two decisions interact here, and both are easy to undo by accident.**

Contact is **required** to see the score. A required field sprung after eight
taps is what makes a booth visitor feel had, so the hero states up front that a
name and a mobile or email will be asked for at the end. **If that hero line
goes, the gate becomes a trap**, and the staff member at the booth is the one
who wears it. The hero and the contact step have to keep telling the same story.

Consent stays **optional** even though the field above it is not. A tick
extracted as the price of a result is not freely given, would not survive being
read back to anyone later, and is worth less than an honest no. Do not "tidy"
this by making the checkbox required.

Contact details are kept whether or not the box is ticked, so the checkbox
governs *follow-up contact* rather than storage. Three things follow from that
and must not drift apart:

- the checkbox copy says "MetroPaws may contact me", not "may store";
- a line beneath it says plainly that what you enter is saved either way;
- `consent_given` is stored per row and is a column in the spreadsheet, so
  whoever works the leads can see who actually agreed.

Adding a wellness-check clause to the privacy policy is still open. Today the
policy does not describe this collection.

Repointing the announcement bar hides the Founding 50 *line*, not the campaign:
its nav link, the gold "Reserve Your Spot" header CTA and its footer entry all
stay.

## The rubric lives in two files, by hand

[`backend/app/domain/wellness_scoring.py`](../../backend/app/domain/wellness_scoring.py)
and [`website/lib/wellness-scoring.ts`](../../website/lib/wellness-scoring.ts)
are mirrors, the same arrangement as `directory_taxonomy`. Editing questions,
points, bands or advice means editing **both**, and the strings must match
character for character.

They exist separately on purpose. **The client computes what is displayed; the
server computes what is stored; neither reads the other's number.** The visitor
sees a score the instant they answer the last question, with no network in the
path, which is what makes the booth interaction survive venue wifi and a cold
Render dyno. The payload carries answer *slugs* (`full`/`partial`/`none`) and
never points, so a browser can misreport which radio was tapped but cannot
invent a score. The POST response returns the server's result and the page
`console.warn`s on a mismatch without ever replacing the number on screen.

The TS mirror was generated from the Python one so the two started identical,
and both were checked against 319 answer sets, including every single-area
downgrade. That check was a throwaway; there is no standing test for drift
beyond the runtime reconciliation and the header comments in both files.

Two rules that are easy to get wrong when editing either copy:

- an area is **strong only at full marks**, not at a ratio;
- the roadmap ranks by points/max ascending, then by **max points descending**
  (a 0/20 vaccination gap outranks a 0/10 grooming gap), then declaration order.
  Without the second key the order is not deterministic and two people
  comparing phones at the booth can see different plans.

## Why the prototype's visuals did not survive

`DESIGN.md` has no success, warning or danger tokens, and gold may never be a
decorative fill, so the gold conic score ring and the green/amber/red bands both
had to go. A ring encoding a score also needs a legible remainder, and gold
against `--color-ink-faint` is about 1.1:1.

What replaces them: a navy panel whose only gold element is the numeral (a stat
figure, about 6.6:1 on navy), and a **four-rung band ladder** with the visitor's
rung inverted. A red badge says "you are bad"; a ladder says "here is the scale
and here is you", which also makes 49 against 51 read as just below a line
rather than a change of category, and works without colour vision.

The question card is **navy rather than cream** because on cream an unselected
option is a 1.02:1 fill difference behind a faint border, which is invisible at
arm's length in a noisy hall.

Eyebrows on this page use `--color-gold-deep`, not `--color-gold`: gold on cream
is about 2.3:1 and fails AA at 14px semibold. **That is a site-wide bug** —
`getting-started-hero.tsx` and others still have it — and fixing the rest is
open.

## Operating notes

- **`?src=wpe2026`** maps to the stored source `WPE2026_BOOTH612`. The mapping
  is an allowlist, not a passthrough: the value lands in a spreadsheet cell and
  Excel evaluates text that opens with `=`. Anything unrecognised falls back to
  `website_wellness_check`, so a mistyped QR still captures the submission.
- The booth QR is rendered on `/admin/wellness-checks` so nobody retypes the URL
  into a third-party generator and loses the tag.
- **The admin list is unpaginated** and the export has no limit. The admin has
  no pagination anywhere, so a default limit would quietly cut a busy expo
  weekend short with nothing on screen to say so.
- **The page must never promise to send anything.** ZeptoMail credit lapsed
  around 2026-08-22 and there is no SMS path, so the contact step offers a
  callback and the visitor's takeaway is print/save-as-PDF. Revisit that copy
  only once outbound email actually works again.
- Required fields are enforced **server side as well as in the form**: a
  model validator rejects a submission with no email and no mobile, so a
  direct call to the public endpoint cannot add rows nobody can follow up
  on. Loosening the form alone will not loosen the API.
- The public POST is rate limited to 30/minute per IP via the extracted
  `app/domain/rate_limit.py`. Deliberately far looser than `/auth/check-email`'s
  5/minute: a booth queue can share one NAT'd address, so a tight limit blocks
  visitors rather than bots. It is a speed bump, not a control — the store is
  per-process and resets on deploy. The real remedies are the `source` filter
  and `DELETE /admin/wellness-checks/{id}`.
- **No CAPTCHA before the expo.** It would mean a new dependency, a new env var
  in both `.env` files and in `deploy.ps1`'s `$renderEnvKeys`, a new failure mode
  on venue wifi, and the loss of the instant result.

## Deploy order

No migration: `wellness_checks` is a brand-new table, so `create_all()` at
`app/main.py` creates it on the next startup, including on Render. No new
environment variable, so `$renderEnvKeys` is untouched.

1. `backend\deploy.ps1 -Env dev`, then check `/docs` for the four new routes.
2. Website to `staging-metropaws-website` `main` (staging points at the **dev**
   backend) and click through.
3. `backend\deploy.ps1 -Env prod`.
4. Website to `metropaws-website` **`master`** (not `main`, which is stale).
5. Print the booth QR, scan-test the printed copy on two phones.
6. Freeze 48 hours before the expo.

Still worth checking on staging: the airplane-mode path (result still renders,
queued row appears exactly once after reconnecting), the Android back gesture
mid-check, and the print preview, where the navy panel must come out as a
bordered white block rather than an empty rectangle.

## Open, not done

- A privacy-policy clause covering this collection.
- `_excel_safe()` on the exports: `pet_name` and `owner_name` are free text and
  Excel evaluates a cell opening with `=`, `+`, `-` or `@`. A pre-existing gap
  that also affects the founding-reservations export, so it is Mario's call
  rather than a silent addition.
- The site-wide gold-on-cream eyebrow contrast fix.
- Whether account closure should reach these rows. Today it cannot; there is no
  FK to `members.id`.
