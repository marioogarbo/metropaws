# Research: MetroPaws Protection Choice

**Feature**: `001-protection-choice` | **Date**: 2026-11-04 (revised the same day against the real repo) | **Plan**: [plan.md](./plan.md)

Sources checked:

- This repo (`main` at `0ea9309`): `backend/CLAUDE.md`, `website/CLAUDE.md`, `mobile/CLAUDE.md`, `context/features/monthly-subscriptions.md`, `context/sessions/2026-08-15-emergency-pool-and-preactivation-claims.md`
- The Rev. 0 starter ZIP, which the client sent on 2026-10-30 and was extracted to `Downloads\METROPAWS_Protection_Choice_Website_and_App_Source_Rev0\`. Its three handoff docs are copied into [reference/](./reference/).

---

## R0. Review of the Rev. 0 starter package

**What was run (2026-11-04):**

- Tests: `cd api && npm test` gave **14 passed, 0 failed**.
- Demo API (`127.0.0.1:8787`): `/health` and `POST /api/v1/demo/preview` gave correct answers.
- Demo website (`127.0.0.1:5500`): renders cleanly with no console errors. The calculator gave Deluxe, ₱700 premium, ₱400 used → ₱500 applied, ₱200 top-up, ₱0 left, which is correct.
- Demo app: `npm install` succeeded (Expo SDK 54). Not run on a device.

**Verdict:** a careful, correct **prototype**. The rules are right, the warnings are clear, and live insurance features are switched off. **None of its code can be dropped into MetroPaws as it is.** Keep its wording, layout and rules, and rebuild them inside this repo.

| # | Finding | Severity | What to do |
|---|---------|----------|------------|
| F1 | The demo app is **React Native/Expo**. MetroPaws' app is **Flutter** (`mobile/`). No app code is reusable. | High | Rebuild as one Flutter screen plus a card in the existing Benefits hub. |
| F2 | The demo website is plain HTML/CSS. The real site is **Next.js 15 + Tailwind v4 + shadcn/ui**. The demo CSS styles plain tags (`*`, `body`, `h1`–`h3`, `p`, `a`, `button`, `footer`), so adding it would restyle the whole site. | High | Rebuild as Tailwind components, designed with `/impeccable` against `website/PRODUCT.md` and `website/DESIGN.md`. |
| F3 | The calculator rule is written **3 times** with different field names. The website and app versions use decimal numbers, which drift: one case gives 199.70000000000002 instead of 199.70 (the `float-trap` case in [contracts/calculator-cases.json](./contracts/calculator-cases.json)). | Medium | One copy, on the server (R4). This matches the house rule "the app NEVER derives a price". |
| F4 | Wrong colours (navy `#10213E`, gold `#E3B34F`). MetroPaws uses navy `#263258` and gold `#b89a3e` (`mobile/.impeccable.md`, `website/DESIGN.md`), with Montserrat. | Low | Use the existing tokens. |
| F5 | **Wrong benefit model.** The ZIP treats the Emergency Benefit as one amount **per member per year**. In MetroPaws each **pet** has its own Emergency pool for its **365-day plan term**, starting at `plan_activated_at`. | High | Per-pet everywhere: the spec and calculator were updated. |
| F6 | The ZIP has no real balance. MetroPaws already has one: `GET /members/me/wallet` returns each pet's `emergency_{wallet,pending,used,remaining}_centavos`. It also ignores **monthly vesting**: the Emergency pool opens only after 3, 3 or 4 straight payments (Standard, Deluxe, Premium; Agreement §5.5). | Medium | Phase 1 shows the real per-pet balance and the "not available yet" state. |
| F7 | The ZIP assumes separate **CSR / finance maker / finance checker / compliance** roles. MetroPaws has `member`, `admin` and clinic logins only. | Medium | Use the existing two-admin rule (`REIMBURSEMENT_ENFORCE_DUAL_CONTROL`) instead of a new role system (R8). |
| F8 | The ZIP ignores 2 existing plan rules (`app/domain/plan_term_utils.py`): (a) a mid-term **upgrade** needs the pet's benefits to be completely unused, and (b) every **renewal or upgrade replaces** the benefits and restarts the 365 days. | High (Phase 2) | Client decision needed before Phase 2 (R9). |
| F9 | "Burial" may be a **service, not insurance** (gate G2). | Medium | Keep the product type as data. Classify under G2. |
| F10 | The demo Help screen offers "Policy status" before any policies exist. | Low | Phase 2 only. |
| F11 | Plan prices and benefits in the ZIP **match** `backend/scripts/seed.py` and the live site: Standard ₱2,999 / ₱300 a month / ₱2,000 / ₱300; Deluxe ₱5,999 / ₱600 / ₱4,000 / ₱900; Premium ₱9,999 / ₱900 / ₱7,000 / ₱1,500. | OK | None. |

**Biggest risk (legal, not code):** see R12.

---

## R1. Website

- **Decision:** a new public page `website/app/protection-choice/page.tsx` plus components in `website/components/protection-choice/`, and a small teaser on `website/app/page.tsx` near the existing pricing section. Built with Tailwind v4 and shadcn/ui, and designed with `/impeccable craft`.
- **Facts:**
  - Plans already come from the backend (`components/pricing-cards.tsx`, `components/plans-section.tsx`, `app/components/PricingSection.tsx`, `lib/api.ts`).
  - There is **no test tool**; `package.json` only has `lint`.
  - Deployed on Vercel.
  - The staff admin portal lives at `app/admin/(protected)/`, including `settings/`.
  - Text rules: body text at most 14px (`text-sm`), light mode only, WCAG AA, functions take at most 3 arguments (clean-code skills).
- **Alternative rejected:** an iframe or copy of the ZIP page. It looks foreign, duplicates the navigation and hard-codes the prices.

## R2. App

- **Decision:**
  - A new `mobile/lib/features/member/screens/protection_choice_screen.dart`, opened from a new card on the existing **Benefits hub** (`benefits_screen.dart`).
  - State goes in the existing **`MemberBloc`** (new events and states). The house rule forbids a new BLoC for something a feature BLoC owns.
  - Data goes through `core/services/api_service.dart` and `core/constants/api_constants.dart`, with the model in `core/models/`.
  - Styling uses `theme.dart` tokens only.
- **Hard stops respected:** no new dependency, no change to the routing structure or the bottom navigation, no file deletions.
- **Flag:** read from `GET /settings/mobile-config`, cached the same way as `directProviderPaymentEnabled`. Default and fetch-failure state is **hidden**.
- **House rule:** `mobile/CLAUDE.md` must be updated with the new pattern in the same change.

## R3. Backend

- **Facts:**
  - FastAPI + SQLAlchemy + PostgreSQL (Supabase), deployed on Render (free tier, so it can be slow after idling).
  - Business rules live in `app/domain/`, contracts in `app/schemas/<subject>.py` (re-exported from `__init__`), and one router per subject.
  - New tables are created by `create_all` on startup. Changes to existing tables need a step in `scripts/migrate.py`.
  - Tests use pytest. `tests/routes_snapshot.json` must be regenerated when routes change (`tests/generate_routes_snapshot.py`).
- **Production rules:** dev database only. No seed or `create_all` against production ever, and `migrate.py` on production only when Mario asks. A guard hook in `.claude/settings.json` enforces this. Any new environment variable must be added to the allowlist in `deploy.ps1` (Phase 1 adds none).

## R4. One calculator, on the server

- **Decision:** `backend/app/domain/protection_choice.py` holds the only copy of the maths, in whole centavos. The website and app show what it returns. The pytest suite runs every case in the shared case file.
- **Rationale:** fixes F3. It follows the existing rule that prices are computed server-side only (`GET /payments/quotes`), and needs no new test tool on the website.
- **Alternatives rejected:**
  - A TypeScript and a Dart copy: two more copies of a money rule, and the website has nothing to test them with.
  - Adding Vitest just for this: a new dev dependency for one function.
- **Risk:** a Render cold start can delay the first calculation. Show a loading state and wait about 250 ms after the visitor stops dragging before calling. The pricing section already depends on the same API.

## R5. Plan figures source

- **Decision:** use the existing `plans` table (`price`, `price_monthly`, `reimbursement_wallet_centavos`, `emergency_wallet_centavos`, `vesting_*`). **No new Plan Schedule table.** Admins already edit plans at `/admin/plans`.

## R6. Feature switches

- **Decision:** `AppSetting` rows, using the same key/value pattern as `booking_enabled` and `direct_provider_payment_enabled`:
  - `protection_choice_preview_enabled` (Phase 1)
  - `protection_choice_desk_enabled`, `protection_choice_requests_enabled` (Phase 2)
- **Defaults:** all **off**, including Phase 1, until the legal team approves the wording.
- **Exposure:**
  - The app reads them through `GET /settings/mobile-config`.
  - The website reads them through a public `GET /settings/protection-choice`.
  - Admins change them with `PUT /admin/settings/protection-choice` on the website Settings page.
- **Enforcement:** the server refuses Phase 2 routes while their switch is off.

## R7. Emergency balance and vesting (Phase 1)

- **Decision:** the app shows each pet's real Emergency figures from `wallet_usage`, and pre-fills the calculator's "already used" with **used + pending**. A pet whose pool hasn't vested shows the server's label verbatim ("Not available yet"). A pet with an **expired** plan shows "Renew to use Protection Choice". The website calculator keeps "already used" as a typed-in value.

## R8. Money in Phase 2: reuse the wallet

- **Decision:** a new `protection_allocations` table (amounts reserved or committed to an insurer premium for one pet and term), with an append-only `protection_allocation_events` table, the same pattern as `reimbursements` + `reimbursement_events`.
  - `reimbursement_utils.wallet_usage` is extended so that **reserved** counts as Emergency *pending* and **committed** counts as Emergency *used*.
  - Claims and premiums then share one pool, one `with_for_update()` lock and one "remaining" figure, so **double counting can't happen by design**.
  - Committing always needs a **second, different admin**. This is not optional, unlike the claim setting.
  - Money out stays a **manual admin transfer** with a reference number, like today's direct-to-provider payouts. No PayMongo disbursements.
- **Alternative rejected:** a separate ledger beside the wallet. Two sources of "remaining" would drift, as the Emergency pool already did once.

## R9. Conflicts with existing plan rules (client decision before Phase 2)

1. **Upgrade lock.** `benefits_untouched` blocks a mid-term upgrade once anything is used or pending. A committed premium would therefore stop the pet upgrading.
   - Options: (a) accept it and say so before the member commits; (b) leave protection allocations out of the untouched test.
   - Suggested: **(a)**. It is simplest and honest.
2. **Renewal resets.** A renewal or upgrade replaces benefits and restarts the term. Because `wallet_usage` counts from `plan_activated_at`, an allocation stays with the term it was made in. The insurer's policy year may not line up with the pet's plan year.
   - Options: (a) start each policy on the pet's plan activation date; (b) allow a new allocation each plan term for the next policy year.
   - Needs MetroPaws and the insurer to agree.
3. **Monthly payers:** no allocation until the Emergency pool has vested (3, 3 or 4 payments).

## R10. Insurer connection (Phase 2)

- **Decision:** one adapter per insurer, with 3 possible ways in: (a) signed online events (webhook), following the PayMongo signature-check pattern in `app/paymongo.py`; (b) admin enters the confirmation and attaches the insurer's document through `storage.save_upload` (PDF); (c) file import.
- **"Active" needs:** a policy reference, the pet, the product, start and end dates, the evidence file, and a second admin's confirmation.

## R11. Help desk (Phase 2)

- **Decision:** new `assistance_cases` + `assistance_case_events` tables. Member routes under `/members/me`, and an admin page at `app/admin/(protected)/protection-choice/`.
- **Notifications:** in-app notifications plus best-effort email, following `reimbursement_utils.notify_status`. Push notifications don't exist yet.

## R12. Legal and regulatory (gate G1; research can't settle these)

Questions for a **Philippine insurance lawyer**, answered in writing before any Phase 2 switch is turned on:

1. Does acting as "coordinator" (telling members about products, recording choices, referring them, tracking status) count as soliciting, or as acting as an insurance agent or broker, which needs an Insurance Commission licence?
2. Can members put part of a membership benefit (the Emergency pool) towards a premium, or could that count as a prohibited rebate or inducement?
3. Who may collect and pass on premiums and top-ups? MetroPaws already takes membership payments through PayMongo. **Routing insurance premiums through it is off-limits without clearance.**
4. Is pet burial or cremation insurance, or a service?
5. Under the Data Privacy Act of 2012, what notice, consent and data-sharing agreement are needed to share member and pet details with the insurer? Does the published Privacy Policy need an update?
