# Quickstart: Proving Protection Choice Works

**Feature**: `001-protection-choice` | Details: [contracts/](./contracts/), [data-model.md](./data-model.md)

## Prerequisites

- This repo on branch `001-protection-choice`.
- **The dev database only.** `APP_ENV` unset or `dev`. Check the `[config] APP_ENV=dev db=…ap-southeast-2…` banner before every run. Never test against production (`backend/CLAUDE.md`, "Production Database — Hard Rules").
- Dev test accounts:
  - one member with a pet on each plan (Standard, Deluxe, Premium)
  - one monthly payer who hasn't vested
  - one pet with an expired plan
  - one pet with a pending Emergency claim
  - for Phase 2, two admin accounts

## Phase 1 checks

1. **Calculator cases (backend).** `cd backend && pytest tests/test_protection_choice.py`.
   **Expected:** every case in `contracts/calculator-cases.json` passes, including `float-trap` and `used-over-allocation`; `rejected` cases get their HTTP status. Then run the whole suite (`pytest`). **Expected:** it is still green, with `tests/routes_snapshot.json` regenerated for the new routes.
2. **Switch off by default.** On a freshly seeded dev database:
   - **Expected:** `GET /settings/protection-choice` returns every value `false`.
   - **Expected:** `GET /protection-choice/preview` returns 404.
   - **Expected:** the website shows no teaser or page link, and the app's Benefits hub shows no card.
3. **Switch on (dev).** Turn on `preview_enabled` from the website's admin Settings page.
   - **Expected:** the teaser, `/protection-choice` page and app card appear without a redeploy or app release.
4. **Wording scan.** Search the built website pages and the app's Dart strings for the banned phrases in `contracts/ui-wording.md`. **Expected:** 0 matches, and all 4 disclaimers present.
5. **Website.** `cd website && npm run lint && npm run build`, then check `/protection-choice` at 390 px and 1440 px wide.
   - **Expected:** no sideways scrolling.
   - **Expected:** the calculator can be reached in 2 taps or fewer from the home page.
   - **Expected:** results for AC-2 to AC-5 match the case file.
   - **Expected:** the existing home page and pricing look unchanged (compare screenshots before and after).
6. **App.** `cd mobile && flutter test`, then `flutter run` against dev.
   - **Expected:** the Benefits hub card opens one section per pet, with the right plan, the real Emergency left and "Insurance: not active".
   - **Expected:** the pending-claim pet pre-fills "already used" with that claim.
   - **Expected:** the not-vested and expired pets show their labels and ₱0 available.
   - **Expected:** no way to apply or pay.
7. **Old app compatibility.** An app build from before this change still opens and loads `GET /settings/mobile-config`. The new field is only an addition.

## Phase 2 checks (dev only, and only after gates G1 to G7 are signed)

8. **Happy path.** Request, then referred, quoted, applied, underwriting, premium pending (reserve), pending verification. Upload evidence, then a second admin approves and activates.
   - **Expected:** wording exactly as in `ui-wording.md`.
   - **Expected:** "active" only with a policy reference, dates and evidence.
9. **No double counting.** Deluxe pet with ₱400 of approved Emergency claims; reserve against a ₱700 premium.
   - **Expected:** ₱500 reserved, ₱200 top-up.
   - **Expected:** a new ₱100 Emergency claim is refused ("Insufficient Emergency balance").
10. **Same admin.** The proposer tries to approve. **Expected:** `409 SAME_PERSON`.
11. **Decline or cancel before active.** **Expected:** the reservation is released and the Emergency remaining goes back to its earlier amount.
12. **Upgrade lock** (research R9). After any allocation, a mid-term upgrade is hidden or refused, and the app explains why. (Or, if the client chose option (b), it is allowed.)
13. **Renewal.** Renew the pet. **Expected:** the new term starts with a full Emergency pool. The old term's allocation stays in the old term.
14. **Access checks.** Member A asks for member B's requests or cases. **Expected:** 404. Every `/admin/protection-choice/*` route without an admin token returns 403.
15. **Repeat requests.** Send the same `Idempotency-Key` twice. **Expected:** one allocation.
16. **Insurer events.** A bad signature, an old timestamp and a repeated `event_id` are each refused. An event never sets `active`.
17. **Account deletion.** Close a member who has requests. **Expected:** the money records stay, anonymised; case messages are cleared; `delete-account` page text matches.
