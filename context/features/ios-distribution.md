# iOS distribution — scaffolded, unbuildable here, not yet submittable

**Status (2026-09-07, branch `ios-integration`):** the iOS platform exists in the
repo for the first time. Nothing has been compiled and no Apple account exists
yet. There is no listing and no TestFlight build.

**Owns:** `mobile/ios/`, and the `IOS_STATUS_LABEL` badge in
`website/components/app-store-buttons.tsx` (still deliberately inert).

## The two operational guides

Written 2026-09-07 as typeset PDFs via the `project-brief` skill, which is where
the client-facing deliverables for this project live. **The Markdown in
`_source\` is the source of truth; the PDF is a build artefact** — edit the
Markdown and re-render, never hand-edit the PDF.

| # | Guide | For | PDF (in `Desktop\Briefs\MetroPaws\`) | Source |
| --- | --- | --- | --- | --- |
| 02 | Apple Developer Account Setup | Sir Romy (business/legal) | `02-documentation-plan-apple-developer-account-setup.pdf` | `_source\02-documentation-plan-apple-developer-account-setup.md` |
| 03 | Building and Publishing for iOS | the developer | `03-documentation-plan-building-and-publishing-for-ios.pdf` | `_source\03-documentation-plan-building-and-publishing-for-ios.md` |

Re-render with:

```
py -3 C:/Users/mario/.claude/skills/project-brief/scripts/brief.py render --source "<path to the .md>"
```

The `project-brief` skill has no "guide" document type, so both are `docplan`
and the covers read **Documentation Plan**. The five types are project, feature,
integration, proposal and docplan; the planning-only sections are declared in
`skip_sections` and the real procedural sections in `extra_sections`, so
`validate` records the departure rather than warning about it.

**A near-duplicate already existed.** `Desktop\Briefs\MetroPaws\ios-setup-and-deployment-guide.pdf`
(26 Aug 2026, docforge, 4 pages) covers the same two halves for the same client.
It is not superseded automatically — see the reconciliation note in
[`mobile-unreleased.md`](./mobile-unreleased.md) before sending anything to the
client, or two documents with different Apple timelines go out under one brand.

The entity-name mismatch appears in both guide 02 (Step 0) and the blocker table
below, so a change to one needs the same change in the other.

### 2 — Account deletion (was a guaranteed rejection)

There was no member-facing deletion path anywhere: not in `mobile/lib/`, and in
the backend only `delete_member_admin`. Guideline 5.1.1(v) has required in-app,
member-initiated deletion since June 2022 and it is one of the most-enforced
rejection reasons; deactivation does not satisfy it.

Now: `DELETE /members/me` + `mobile/lib/features/member/screens/delete_account_screen.dart`.
It **anonymises rather than hard-deletes**, which is not a shortcut — it is what
the published Privacy Policy §5 already promises members:

> "If you close your account, we will delete or anonymize your personal
> information within ninety (90) days, unless we are required by law to retain
> it for a longer period."

Rules and full reasoning: `backend/app/domain/account_deletion.py`, covered by
`backend/tests/test_account_deletion.py` (15 tests).

> **RISK: the uploaded FILES are not deleted — only the references to them.**
> Verified end-to-end against the dev database on 2026-09-12. Deletion nulls
> `pets.photo_url`, `pets.vax_card_url` and `members.photo_url`, but
> `app/storage.py` has **no delete function at all** and nothing anywhere
> removes a stored object, so every image stays in the Supabase Storage bucket
> at its original public URL indefinitely.
>
> This matters twice over. Privacy Policy §5 promises to "delete or anonymize
> your personal information within ninety (90) days", and an orphaned but still
> publicly-fetchable photo is personal information that was neither. And
> `delete_account_screen.dart` tells the member in as many words that "Your pet
> profiles, photos and vaccination cards are removed" — which is currently not
> true; only the link to them is.
>
> Reimbursement receipts are a deliberate exception and should stay: they are
> financial evidence, retained under the "required by law" clause.
>
> Fixing it means adding a delete path to `storage.py` (Supabase object delete
> plus the local-disk fallback) and calling it from
> `domain/account_deletion.py` before the URLs are nulled. Until that ships,
> either do it or soften the wording on the deletion screen — the two must
> agree.

**Deploy order — the app cannot ship before the API:** migrate nothing (no
schema change), but the backend must be deployed to dev and prod *before* an
iOS build carrying the Delete account row reaches a reviewer, or the row 405s.

### 3 — Payment classification

The plan is bought through PayMongo in an external browser. That is the
**correct** side of the line: guideline 3.1.3 requires physical goods and
real-world services to use external payment and forbids IAP for them, and a
MetroPaws plan funds real-world vet and grooming visits plus cash
reimbursements of out-of-pocket spend.

**The risk is misclassification, not the rule.** Reviewers routinely read
"membership plan unlocks app features" as digital content under 3.1.1, which
carries a 30% cut and a rebuild. Mitigation is presentational and must be
prepared before submission:

- App Review notes must lead with the real-world service and name it: vet
  visits, grooming, and reimbursement of money the member already spent.
- The listing description must not read as "unlock premium features".
- Two Google rejections have already been taken on adjacent framing issues
  (`play-store-submission`), so assume the reviewer reads this uncharitably.

**PawPoints rewards: audited 2026-09-07, not a 3.1.1 exposure — because
redemption does not exist.** There is no redeem endpoint (`paw_points.py` serves
only `/balance`, `/history`, `/rewards`), nothing anywhere writes a negative
transaction (`admin/paw_points.py` says so in a comment: "`total_redeemed` reads
0 until redemption ships"), and the Flutter Rewards tab has **no button and no
tap handler** — `canRedeem` only switches colours, shows a "Reachable" chip and
fills a progress bar. Nothing can be exchanged for anything, so no purchase of
digital content occurs and the rule does not attach.

Two things to carry forward rather than forget:

1. **One catalogue item is named "Digital Responsible Fur Parent Badge"**
   (250 pts, `reward_type='recognition'`, `scripts/seed.py`). Points ARE awarded
   on `membership_activation` and `membership_renewal` — i.e. on payment
   (`payments.py` calls `award_points`) — so **if redemption ever ships, that one
   item is a money → digital-badge path** and needs deciding before it goes
   live. The other six are physical merchandise, real-world service credits and
   vouchers, or event access: all safely 3.1.3.
2. **A separate risk today: Guideline 2.1 (App Completeness).** With rewards
   seeded, the tab shows seven of them and prints "**You have enough points!**"
   with nothing to tap. That is a dead end a reviewer can read as unfinished
   functionality. It is also just a poor member experience. Options are to hide
   the tab behind a flag until redemption ships, or reword it as a *progress
   tracker* and say redemption is coming. **Not changed on this branch** — it is
   a product decision, and `pawpoints-framework-doc` records that the PawPoints
   spec (MMS-DWP-001 Part VI) already conflicts with the Member Manual, so the
   wording should be settled against those documents rather than guessed at.

Note also that PayMongo's wallet is still not enabled (see
`paymongo-payment-methods-blocker`): if a reviewer cannot complete a purchase,
that is its own rejection, independent of classification.

### 4 — Demo account

**Held (confirmed 2026-09-07).** Everything worth reviewing is behind a login and
Google already rejected this app once over login access, so the credentials must
go in the App Store Connect **App Review Information** fields — not just exist.
Before submitting, check the account still has at least one pet on an ACTIVE
(non-expired) plan, or the reviewer lands on empty states and sees none of the
app; add a note that admin and clinic roles exist but are staff-only.

## What the iOS build changes about the app itself

Recorded in full in `mobile/CLAUDE.md` → **iOS Platform**. The three worth
knowing outside that file:

- **The floating nav clearance was wrong on every platform.** `kNavClearance`
  was a const 96 that counted no system inset, so the last row of the pet,
  claims and events lists sat under the capsule — ~18pt on Android gesture nav,
  ~28pt on an iPhone (34pt home indicator). Now `navClearanceOf(context)`,
  pinned by `mobile/test/nav_clearance_test.dart`. **This was an Android bug the
  iOS work surfaced**, not an iOS-only fix.
- **iOS renders on Impeller, with no opt-out** (Skia was removed from the iOS
  backend in Flutter 3.29). This UI has never been rendered by Impeller, so the
  nav capsule's two-layer shadows, the three tier gradients and the 6%-alpha paw
  emboss all need looking at on glass.
- **iOS Keychain survives app deletion**, unlike Android's Keystore data, so
  delete-and-reinstall returns signed in. Self-healing for members
  (`AuthBloc._onCheck` clears a rejected token) but not for admin/clinic logins,
  which skip that validation.

## Related external state

- `android-distribution.md` — the Play side, and the inert App Store badge the
  website already renders.
- `play-store-submission` (memory) — the two Google rejections and their causes;
  the media-permission one has no iOS equivalent, the login-access one does.
- `paymongo-payment-methods-blocker` (memory) — why a reviewer may not be able
  to complete a payment at all.
