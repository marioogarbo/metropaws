---

description: "Task list for MetroPaws Protection Choice"
---

# Tasks: MetroPaws Protection Choice

**Input**: Design documents from `specs/001-protection-choice/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/) (`api.md`, `calculator-cases.json`, `ui-wording.md`), [quickstart.md](./quickstart.md)

**Tests**: Included, because the plan asks for them: pytest over the shared case file, a regenerated `tests/routes_snapshot.json`, and a Flutter widget test for the new screen. The website has no test tool by design (research R4), so its checks are `npm run lint`, `npm run build` and screenshots.

**Organization**: Tasks are grouped by user story so each story can be built and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to (US1 to US5)
- Paths are from the repo root (`backend/`, `website/`, `mobile/`)

## Read this first

- **Task phases are not spec phases.** In this file, *Release 1* means spec Phase 1 (information and preview) and *Release 2* means spec Phase 2 (live coordination).
  - Release 1 = task Phases 1 to 5 (T001 to T051).
  - Release 2 = task Phases 6 to 10 (T052 to T104). All of Release 2 is built on dev with every switch off, and starts only after T052.
- **Dev database only.** Before any backend command, read the `[config] APP_ENV=dev db=…ap-southeast-2…` banner. Never run seed, `create_all` or migrate against production.
  - Production deploys, production table creation and turning any switch on in production happen only on Mario's explicit instruction.
  - Release 2 switches stay off until gates G1 to G7 are signed.
- **Money is integer centavos everywhere.** ₱ formatting happens at the UI edge only. The website and app never do the calculator maths; they show what `GET /protection-choice/preview` returns.
- **JSON changes are additions only**, so old app versions keep working.
- **No new dependencies** in any project.

### Problems in the design docs, found by checking the code (fixed by the tasks named)

1. **Missing per-pet fields (T004).** As drafted, `GET /members/me/protection-choice` returns no `plan_id`, but the app needs one to call the preview. It also has no per-pet "available" figure, but US2 must show "₱0 available" for pets that aren't vested and pets whose plan has expired. The fix adds `plan_id` and `available_centavos`.
2. **No column for `gate_reference` (T004, T011).** `contracts/api.md` says it is stored "on the `app_settings` row note". `AppSetting` has only `key`, `value` and `updated_at` (`backend/app/models.py:510`), and adding a column would need a `migrate.py` step, which the plan rules out. The fix stores it in companion `app_settings` keys and writes it to the server log.
3. **Exact public-route test (T013, T084).** `backend/tests/test_auth_guards.py` checks that `PUBLIC_SURFACE` is exactly the set of routes reachable without a token. Every new public route must be added there.
4. **Switch check order (T061).** Release 2 member routes must check the switch *after* the auth guard. Otherwise an anonymous caller gets 403 instead of 401, and the same test fails.
5. **Shared app state (T040).** `MemberBloc` is shared by every tab and emits one state at a time, and the other tabs keep replacing it. So the new screen saves what it needs from a `BlocListener` into local state (as `benefits_screen.dart:156` does). It does not rebuild with `BlocBuilder` keyed on the state type.
6. **No test hook in `ApiService` (T040, T042).** `ApiService._client` is private and static. The widget test therefore targets a pure view widget that takes its data as parameters.
7. **Banned phrases in code (T021, T045).** The banned phrases must not appear in shipped website or app code, not even as a "blocked words" list, because the wording scan would then find them. Keep the list only in the scan command and in test files.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the environment, copy the shared test data and align the contract with the real code.

- [ ] T001 Confirm the backend targets dev. From `backend/`, run `python -c "from app import config"` and read the `[config] APP_ENV=… db=…` banner that `backend/app/config.py` prints.
  - Stop if it names `ap-southeast-1` (production).
  - Confirm `git branch --show-current` is `001-protection-choice`.
- [ ] T002 [P] Copy `specs/001-protection-choice/contracts/calculator-cases.json` to `backend/tests/data/protection_choice_cases.json`, creating `backend/tests/data/`. The spec copy stays the master; never edit the test copy by hand.
- [ ] T003 [P] Capture "before" screenshots of the website home page at 390 px and 1440 px wide into `specs/001-protection-choice/screenshots/before/`. Use `cd website && npm run dev` with `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_BACKEND_URL` pointing at the local dev backend. T030 compares against these.
- [ ] T004 [P] Amend `specs/001-protection-choice/contracts/api.md`:
  - (a) Each pet in `GET /members/me/protection-choice` also returns `plan_id` and `available_centavos`. `available_centavos` is `0` when `emergency_vested` is false or `plan_status` is `expired`; otherwise it equals `emergency_remaining_centavos`.
  - (b) `gate_reference` is stored in the companion `app_settings` keys `protection_choice_desk_gate_reference` and `protection_choice_requests_gate_reference`, and written to the server log. `AppSetting` has no note column, and Release 1 adds no columns.
  - (c) `GET /settings/mobile-config` later gains `protection_choice_desk_enabled` (T070) and `protection_choice_requests_enabled` (T085), both as additions.
  - (d) A new section for `POST /integrations/insurers/{insurer_id}/events` notes that it is public and listed in `PUBLIC_SURFACE`.

---

## Phase 2: Foundational (Blocking Prerequisites for US1 and US2)

**Purpose**: The three switches, the single calculator and the public preview route. The website (US1) and the app (US2) both call `GET /protection-choice/preview`, so the route lives here.

**⚠️ CRITICAL**: US1 and US2 cannot start until this phase is complete.

### Tests first

- [ ] T005 Write calculator unit tests in `backend/tests/test_protection_choice.py`. Run them and confirm they fail, because the module doesn't exist yet.
  - Load `tests/data/protection_choice_cases.json` and parametrize over `valid`, using each `id` as the test id.
  - Call `protection_choice.calculate(allocation_centavos=emergencyWalletCentavosByPlan[plan], premium_centavos=premium, used_centavos=used)`.
  - Assert `available`, `applied`, `topup`, `remaining` and `used_was_capped` against `expect`.
  - Assert the invariants `applied + remaining == available` and `applied + topup == premium`, and that every output is an `int`.
  - Assert that `calculate` raises `ValueError` for a negative premium or a negative used amount.

### Implementation

- [ ] T006 Create `backend/app/domain/protection_choice.py`. It must not import a router or touch a request.
  - **Constants:**
    - `PREVIEW_ENABLED_KEY = "protection_choice_preview_enabled"`
    - `DESK_ENABLED_KEY = "protection_choice_desk_enabled"`
    - `REQUESTS_ENABLED_KEY = "protection_choice_requests_enabled"`
    - `DESK_GATE_REFERENCE_KEY` and `REQUESTS_GATE_REFERENCE_KEY`
    - `PREMIUM_MAX_CENTAVOS = 2_000_000`
    - `INSURANCE_NOT_ACTIVE = "not_active"`
  - **`switch_enabled(db, key) -> bool`:** only the stored value `"true"` counts as on; a missing row is off.
  - **A frozen dataclass `AllocationPreview`** with the fields `allocation_centavos`, `used_centavos`, `available_centavos`, `applied_centavos`, `topup_centavos`, `remaining_centavos` and `used_was_capped`.
  - **`calculate(allocation_centavos, premium_centavos, used_centavos)`**, exactly as in data-model.md:
    - `used` is capped to 0..allocation, and `used_was_capped = used > allocation`
    - `available = allocation − used`
    - `applied = min(available, premium)`
    - `topup = premium − applied`
    - `remaining = available − applied`
    - Integers only: no float, no `Decimal`, no rounding. It raises `ValueError` on negative inputs.
  - T005 passes.
- [ ] T007 [P] Create `backend/app/schemas/protection_choice.py` and re-export every name from `backend/app/schemas/__init__.py`:
  - `ProtectionPreviewOut`: fields exactly as `contracts/api.md`, with `insurance_status: Literal["not_active"]`
  - `PetProtectionOut`: the contract fields plus `plan_id` and `available_centavos` (T004)
  - `MemberProtectionChoiceOut`: `insurance_status` and `pets: list[PetProtectionOut]`
  - `ProtectionChoiceSettingsOut`: `preview_enabled`, `desk_enabled` and `requests_enabled`, all `bool`
  - `ProtectionChoiceSettingsUpdate`: the same three bools plus `gate_reference: str | None = None`, stripped; a blank value counts as missing
- [ ] T008 [P] Add `protection_choice_preview_enabled: bool = False` to `MobileConfigOut` in `backend/app/schemas/settings.py`. This is an addition only; the existing fields don't change.
- [ ] T009 [P] Add these entries to `DEFAULT_APP_SETTINGS` in `backend/scripts/seed.py`:
  - `("protection_choice_preview_enabled", "false")`
  - `("protection_choice_desk_enabled", "false")`
  - `("protection_choice_requests_enabled", "false")`
  - Add a comment naming the gate each needs: G1 for preview; G1, G6 and G7 for desk; G1 to G7 for requests.
  - The existing insert-only-if-missing loop and `tests/test_seed.py::test_app_settings_start_at_their_launch_defaults` already cover them.
- [ ] T010 Write route tests in `backend/tests/test_protection_choice.py`, using the `make_plan`, `make_member` and `set_app_setting` fixtures. They fail until T011 and T012 are done.
  - **Settings:**
    - After `seed.seed_app_settings(db)`, `GET /settings/protection-choice` returns all `false`.
    - `PUT /admin/settings/protection-choice` returns 401 without a token and 403 with a member token.
    - Turning on `desk_enabled` or `requests_enabled` without a `gate_reference` returns 422 and changes nothing. With one, the value is stored in the companion key.
    - `GET /settings/mobile-config` returns `protection_choice_preview_enabled: false` by default and `true` after an admin turns the switch on.
  - **Preview:**
    - Returns 404 while the switch is off.
    - With the switch on, every `valid` case gives the expected result over HTTP, against plans created with `emergency_wallet_centavos` from the case file.
    - Each `rejected` case returns its `httpStatus`. `unknown-plan` uses a random uuid.
    - Also: an inactive plan returns 404, and `premium_centavos=450.5` returns 422.
    - Every response has `insurance_status == "not_active"`.
- [ ] T011 Extend `backend/app/routers/settings.py`:
  - `GET /settings/protection-choice` (public) returns `ProtectionChoiceSettingsOut`, using `protection_choice.switch_enabled`.
  - `PUT /admin/settings/protection-choice` (`require_admin`):
    - Upserts the three keys as `"true"` or `"false"`.
    - Requires a non-blank `gate_reference` when turning `desk_enabled` or `requests_enabled` on (422 with a plain-English `detail`) and stores it in the matching companion key.
    - Logs the admin user id, the old and new values and the `gate_reference` with `logging.getLogger(__name__)`.
  - Add `protection_choice_preview_enabled` to `read_mobile_config` **and** to the dicts returned by `update_booking_enabled` and `update_direct_provider_payment_enabled`. Those also return `MobileConfigOut`, so without it they would report the default `false` even when the switch is on.
- [ ] T012 Create `backend/app/routers/protection_choice.py` with `router = APIRouter(tags=["protection-choice"])` and the public route `GET /protection-choice/preview`.
  - **Query parameters:**
    - `plan_id: str`
    - `premium_centavos: int = Query(ge=0, le=PREMIUM_MAX_CENTAVOS)`
    - `used_centavos: int = Query(0, ge=0)`
  - **Responses:**
    - 404 `"Protection Choice is not available yet."` while the preview switch is off.
    - 404 `"Plan not found."` for an unknown plan or one with `is_active` false.
    - Otherwise, the result of `calculate(plan.emergency_wallet_centavos or 0, premium_centavos, used_centavos)` as `ProtectionPreviewOut`.
  - Register the router in `backend/app/main.py` (import it with the other routers and call `app.include_router(protection_choice.router)` after `settings.router`).
  - T010 passes.
- [ ] T013 Add `"GET /protection-choice/preview"` and `"GET /settings/protection-choice"` to `PUBLIC_SURFACE` in `backend/tests/test_auth_guards.py`.
  - Add a comment line for the preview: "public example calculator; reads no member data".
  - `/settings/*` is already explained there.
- [ ] T014 Regenerate `backend/tests/routes_snapshot.json`: from `backend/`, run `python -m tests.generate_routes_snapshot`.
  - Check that the diff of `backend/tests/routes_snapshot.json` adds exactly `GET /protection-choice/preview`, `GET /settings/protection-choice` and `PUT /admin/settings/protection-choice`.
  - Then run the whole suite (`python -m pytest`); it must be green.
- [ ] T015 [P] In `website/app/admin/(protected)/settings/actions.ts`, add:
  - A `ProtectionChoiceSettings` type.
  - `fetchProtectionChoiceSettingsAction()`: `GET /settings/protection-choice`, returning all `false` on failure.
  - `updateProtectionChoiceSettingsAction(update: ProtectionChoiceSettings & { gate_reference?: string })`: `PUT /admin/settings/protection-choice` with the admin token, the same way `updateDirectProviderPaymentAction` sends it. Then call `revalidateAdminAndPublic("/admin/settings", "/", "/protection-choice")` from `website/lib/revalidate.ts`, so the teaser and page appear or disappear without waiting for the 1-hour ISR window.
- [ ] T016 Add a "Protection Choice" section to `website/components/admin/settings-panel.tsx`:
  - One switch, "Show the Protection Choice preview on the website and app", with a line saying it must stay off until legal approves the wording (G1).
  - The two Release 2 switches, shown read-only as "Off: needs gates G1 to G7".
  - Load the initial values in `website/app/admin/(protected)/settings/page.tsx` alongside `fetchSettingsAction()` (with `Promise.all`) and pass them in as a new prop.
  - Show a toast with `sonner` on save and on failure, like the existing toggles.

**Checkpoint**: The switches exist and are off. The calculator passes every case. The preview route works on dev when switched on. Both the website and the app can now be built.

---

## Phase 3: User Story 1 - Visitor learns about Protection Choice on the website (Priority: P1) 🎯 MVP

**Goal**: A public "coming soon" page and a home-page teaser with the example calculator. Both are hidden while the switch is off, and nothing on them can be bought or applied for.

**Independent Test**: With the preview switch on (dev), open `/protection-choice` at 390 px and 1440 px.
- The plan figures match spec US1 scenario 1.
- AC-2 to AC-5 give the results in `contracts/calculator-cases.json`.
- The three required disclaimers are present.
- No button leads to buying, applying or paying.
- With the switch off, the page returns 404 and the teaser is gone.

- [ ] T017 [US1] Run `/impeccable shape` for the Protection Choice page and the home teaser, and save the result to `specs/001-protection-choice/website-shape.md`.
  - First load the design context: `cd website && node .claude/skills/impeccable/scripts/load-context.mjs`.
  - Design against `website/PRODUCT.md`, `website/DESIGN.md` and `specs/001-protection-choice/contracts/ui-wording.md`.
  - Save the agreed shape (section order, calculator layout at 390 px and 1440 px, loading, error and capped states) to `specs/001-protection-choice/website-shape.md`. T018 to T028 are built to it.
- [ ] T018 [P] [US1] Create `website/lib/peso.ts`:
  - `formatCentavos(centavos: number): string` gives ₱ with thousands separators, showing centavos only when they aren't zero (`₱450`, `₱450.50`).
  - `parsePesoToCentavos(text: string): number | null` works on the string itself: it strips commas, spaces and `₱`, allows at most 2 decimals and no negatives, so `"450.50"` becomes `45050` without float maths. It returns `null` for anything invalid.
- [ ] T019 [P] [US1] In `website/lib/api.ts`:
  - Add the optional fields `reimbursement_wallet_centavos`, `emergency_wallet_centavos` and `vesting_emergency_payments` to the `Plan` interface (the backend already sends them).
  - Add a `ProtectionPreview` type with the contract fields.
  - Add `getProtectionChoicePreview(query: { planId: string; premiumCentavos: number; usedCentavos: number })`, which calls `GET /protection-choice/preview` through the existing `api` axios instance.
- [ ] T020 [P] [US1] Create `website/lib/protection-choice.ts` (server only):
  - `getProtectionChoiceSettings()` uses `fetchPublicContent("/settings/protection-choice")` from `website/lib/public-content.ts` and returns `null` when the backend can't be reached.
  - `previewSwitch(): Promise<"on" | "off" | "unknown">`. "Unknown" (backend unreachable) is kept separate from "off" because T026 and T027 handle them differently.
- [ ] T021 [P] [US1] Create `website/components/protection-choice/wording.ts` holding the exact Release 1 strings from `contracts/ui-wording.md`:
  - `INSURANCE_NOT_ACTIVE` ("Insurance: not active")
  - `DISCLAIMER_NOT_INSURER` (disclaimer 1)
  - `DISCLAIMER_EXAMPLE_ONLY` (disclaimer 2)
  - `DISCLAIMER_SAME_PESO` (disclaimer 3)
  - `monthlyVestingDisclaimer(payments: number)` (disclaimer 4)
  - Do **not** put the banned phrases in any website file, or the T045 scan will match them.
- [ ] T022 [P] [US1] Create `website/components/protection-choice/emergency-amounts.tsx` (async server component).
  - Load plans the same way `website/components/plans-section.tsx` does (`fetchPublicContent("/plans")`).
  - For each active plan, show the annual price, the monthly price, the Wellness Benefit (`reimbursement_wallet_centavos`) and the Emergency Benefit (`emergency_wallet_centavos`).
    - Use the same unit handling that `website/components/pricing-cards.tsx` uses for `price` and `price_monthly`.
    - Format the centavo amounts with `formatCentavos`.
  - Put disclaimer 3 next to the figures, and disclaimer 4 per plan, using its `vesting_emergency_payments`.
  - If plans can't be loaded, show "Plan figures are not loading right now". Never show hardcoded figures (FR-002).
- [ ] T023 [US1] Create `website/components/protection-choice/allocation-calculator.tsx` (`"use client"`; props: `plans`).
  - **Inputs:**
    - A plan choice (default Standard).
    - An example premium slider from ₱0 to ₱20,000 in ₱50 steps, with a matching text field parsed by `parsePesoToCentavos`.
    - An "Emergency Benefit already used" field (default ₱0).
  - **Calling the server:** call `getProtectionChoicePreview` 250 ms after the last change. Do no maths in the browser.
  - **Results:** show the allocation, already used, available, applied, remaining and member top-up from the response, in an `aria-live="polite"` region.
    - When `used_was_capped` is true, add a note that "already used" was capped at the plan's Emergency Benefit.
    - Put disclaimer 2 under the results.
  - **States:**
    - Loading: the message explains that the calculator is starting up, because a Render cold start can take 30 to 60 seconds.
    - Error: a message with a retry button.
  - No buy, apply, quote or pay buttons. Touch targets at least 44 px. Body text at most `text-sm`.
- [ ] T024 [P] [US1] Create `website/components/protection-choice/how-it-works.tsx` with 4 steps:
  1. Your pet's plan includes an Emergency Benefit.
  2. When Protection Choice opens, you may choose to put part of it towards a licensed insurer's pet accident or pet burial/cremation cover.
  3. The insurer explains the product, sets the price, decides cover and handles claims.
  4. Anything the premium needs beyond your pet's balance is a top-up paid through the insurer.
  - Also state that money put towards a premium can't also pay emergency claims (spec edge case).
  - This is draft wording for legal review, with no banned phrases.
- [ ] T025 [P] [US1] Create `website/components/protection-choice/protection-faq.tsx`, reusing `website/components/faq-accordion.tsx`. Questions and the gist of each answer:
  - Is MetroPaws an insurer? No, MetroPaws only coordinates.
  - When will it be available? Only after approvals; no date is given.
  - Is this extra money? No. It is the pet's existing Emergency Benefit, and the same peso can't be used twice.
  - I have two pets. Each pet has its own amount, and one pet's amount can't pay for another pet's cover.
  - Can I get accident and burial cover for the same pet? Yes; both draw on that pet's one balance.
  - I pay monthly. The Emergency Benefit opens after the first 3 or 4 payments, depending on the plan.
  - What happens at renewal? The pet gets a fresh Emergency Benefit, and nothing carries over.
- [ ] T026 [P] [US1] Create `website/components/protection-choice/coming-soon-teaser.tsx` (async server component).
  - It returns `null` unless `previewSwitch()` is `"on"`. If the answer is unknown, only the teaser is hidden; the rest of the home page is unaffected.
  - Otherwise it shows a quiet section with a "coming soon" heading, disclaimer 1 and a link to `/protection-choice#calculator`. No buy or apply wording.
- [ ] T027 [US1] Create `website/app/protection-choice/page.tsx` (depends on T020 to T026):
  - `metadata` title: "Protection Choice (coming soon) | MetroPaws Wellness Club".
  - `previewSwitch()` is `"off"`: call `notFound()`.
  - `"unknown"` during `next build` (`process.env.NEXT_PHASE === PHASE_PRODUCTION_BUILD`, from `next/constants`): also call `notFound()`. A build then never shows unapproved content and never fails because the backend is asleep.
  - `"unknown"` at any other time: throw an error, so Next keeps serving the last good version of the page. Otherwise the hourly background refresh, which is the request most likely to hit a Render cold start, would replace the live page with a 404 for up to an hour.
  - Lay it out like `website/app/wellness-check/page.tsx` (`SiteHeader`, `SiteFooter`, `overflow-x-clip`).
  - Sections, in the `ui-wording.md` order:
    1. Coming-soon heading with disclaimer 1
    2. `EmergencyAmounts`
    3. `AllocationCalculator` with `id="calculator"`
    4. `HowItWorks`
    5. `ProtectionFaq`
    6. The site's existing register button, linking to `/register`
- [ ] T028 [US1] In `website/app/page.tsx`, render `<ProtectionChoiceTeaser />` directly after `<PlansSection />`. The calculator is then 1 tap from the home page (SC-005 allows at most 2).
- [ ] T029 [US1] Run `cd website && npm run lint && npm run build`. Fix every error and warning in `website/app/protection-choice/`, `website/components/protection-choice/` and the other changed files.
- [ ] T030 [US1] With the dev backend and the preview switch on, check `/protection-choice` (`website/app/protection-choice/page.tsx`) at 390 px and 1440 px:
  - No sideways scrolling.
  - The calculator is reachable in 2 taps or fewer from `/`.
  - AC-2 to AC-5 match the case file.
  - The plan figures match spec US1 scenario 1.
  - Capture `specs/001-protection-choice/screenshots/after/` and compare the home page with `before/`: only the teaser may differ.
  - Turn the switch off: `/protection-choice` returns 404 and the teaser is gone.
  - The website has no test tool, so check the three cases in T027 (on, off, unknown) by reading the code.

**Checkpoint**: The website preview works on its own and stays hidden while switched off.

---

## Phase 4: User Story 2 - Member previews Protection Choice in the app (Priority: P1)

**Goal**: A Protection Choice card on the Benefits hub that opens one section per pet with a plan. Each section shows the plan, the Emergency Benefit left, "Insurance: not active" and the same server calculator, with "already used" filled in from the pet's real balance.

**Independent Test**: Sign in on dev with test members on each plan, plus one pet that isn't vested, one with an expired plan and one with a pending Emergency claim.
- Each section shows the member's own pets and plan, and always "Insurance: not active".
- The AC-5 inputs give the same answer as the website.
- The not-vested and expired pets show their labels and ₱0 available.
- There is no way to apply or pay.

### Backend for User Story 2

- [ ] T031 [US2] Write member-summary tests in `backend/tests/test_protection_choice.py`, using the `make_member`, `make_pet`, `make_plan`, `make_claim`, `set_app_setting` and `days_ago` fixtures. They fail until T032 and T033 are done.
  - **Access:** switch off → 404; no token → 401; admin token → 403.
  - **Which pets:** only the caller's pets that hold a plan. Another member's pet and a pet with no plan don't appear.
  - **Used:** a Deluxe pet with an approved ₱400 Emergency claim shows used `40000`, remaining `50000`, available `50000` and `insurance_status` `"not_active"` (US2 scenario 1).
  - **Pending** (`pending-claim` case): a pending Emergency claim of `20000` on Deluxe shows pending `20000` and available `70000`.
  - **Not vested** (`not-vested` case): a monthly pet that isn't vested yet has `emergency_vested` false, a `membership_status_label` equal to `membership_status.label_for(...)`, and available `0`.
    - Build the `Subscription` the way `backend/tests/test_subscription_utils.py` does.
  - **Expired** (`plan-expired` case): a pet whose `plan_activated_at` is 366 days ago shows `plan_status` `"expired"` and available `0`.
  - **Same figures:** the Emergency figures equal those from `GET /members/me/wallet` for the same pet.
- [ ] T032 [US2] Add `pet_protection_summary(db, pet, member)` to `backend/app/domain/protection_choice.py`. It returns the per-pet contract fields from T007 and recomputes no wallet maths.
  - **Reuse what `get_wallet` uses** (`backend/app/routers/reimbursements.py:536`):
    - `reimbursement_utils.plan_emergency_wallet_centavos` and `reimbursement_utils.wallet_usage`
    - `plan_term_utils.plan_term` and `plan_term_utils.plan_status`
    - `subscription_utils.for_pet` and `subscription_utils.benefit_available(subscription, BenefitClass.emergency)`
    - `membership_status.status_for` and `membership_status.label_for`
  - **`membership_status_label`:** set only when the pet isn't vested; otherwise `None`.
  - **`available_centavos`:** `0` when the pet isn't vested or its plan has expired; otherwise `max(0, wallet − used − pending)`.
- [ ] T033 [US2] Add `GET /members/me/protection-choice` to `backend/app/routers/protection_choice.py`.
  - The guard is `Depends(auth_utils.require_member)`. The switch is checked inside the handler, so auth fails first; while the switch is off, return 404 `"Protection Choice is not available yet."`.
  - Look up the member the way `_get_member` in `backend/app/routers/reimbursements.py:53` does.
  - List the member's pets that have a `plan_id` and an Emergency Benefit above 0.
  - Return `MemberProtectionChoiceOut` with `insurance_status="not_active"`.
  - T031 passes.
- [ ] T034 [US2] Regenerate `backend/tests/routes_snapshot.json` with `python -m tests.generate_routes_snapshot`; the diff must add only `GET /members/me/protection-choice`. Then run the full `python -m pytest`.

### App for User Story 2

- [ ] T035 [P] [US2] In `mobile/lib/core/constants/api_constants.dart`, add `static const protectionChoice = '/members/me/protection-choice';` and `static const protectionChoicePreview = '/protection-choice/preview';`.
- [ ] T036 [P] [US2] Create `mobile/lib/core/models/protection_choice.dart`:
  - `PetProtectionSummary`: all the contract fields plus `planId` and `availableCentavos`. Read ints as `as int? ?? 0`; the label and expiry date are nullable.
  - `ProtectionChoiceSummary`: `insuranceStatus` and `pets`.
  - `ProtectionPreview`: the contract fields.
  - Each class gets a `fromJson`.
  - `int? centavosFromPesoText(String? raw)`: parses the string itself (strips commas, spaces and `₱`; at most 2 decimals; no negatives), so no `double` ever touches money. Don't copy `_parseAmount` from `reimbursement_screen.dart`, which returns a `double`.
- [ ] T037 [US2] In `mobile/lib/core/services/api_service.dart`:
  - Extend the `fetchMobileConfig()` record with `protectionChoicePreviewEnabled` (`map['protection_choice_preview_enabled'] as bool? ?? false`) and update its doc comment.
  - Add `fetchProtectionChoice()` (authenticated).
  - Add `fetchProtectionPreview({required String planId, required int premiumCentavos, required int usedCentavos})` (no auth). Build the query with `_uri(ApiConstants.protectionChoicePreview).replace(queryParameters: …)`.
  - Both go through `_decode`, so FastAPI `detail` messages reach the screen.
- [ ] T038 [US2] Add the new events and states in `mobile/lib/features/member/bloc/member_event.dart` and `member_state.dart`. No new BLoC.
  - In `mobile/lib/features/member/bloc/member_event.dart`, add `ProtectionChoiceLoadRequested` and `ProtectionPreviewRequested({petId, planId, premiumCentavos, usedCentavos})`.
  - In `mobile/lib/features/member/bloc/member_state.dart`, add `ProtectionChoiceLoading`, `ProtectionChoiceLoaded(summary)`, `ProtectionChoiceFailure(message)`, `ProtectionPreviewLoaded(petId, preview)` and `ProtectionPreviewFailure(petId, message)`.
  - Give `MobileConfigLoaded` a named `protectionChoicePreviewEnabled = false`.
- [ ] T039 [US2] In `mobile/lib/features/member/bloc/member_bloc.dart`:
  - Register handlers for the two new events. Failure states carry the server's `detail`, or "Couldn't load. Pull to retry".
  - In `_onMobileConfig`, save the flag in `_protectionChoicePreviewEnabled` next to `_directProviderPaymentEnabled`, expose it as `bool get protectionChoicePreviewEnabled`, and pass it into `MobileConfigLoaded`.
  - If the fetch fails, the flag stays `false` (hidden).
- [ ] T040 [US2] Create `mobile/lib/features/member/screens/protection_choice_screen.dart` with two widgets.
  - **`ProtectionChoiceView`** is a pure widget (no BLoC) and the widget-test target.
    - It takes `ProtectionChoiceSummary?`, loading and error flags, previews by pet id, and the callbacks `onPremiumChanged(pet, centavos)` and `onRefresh`.
  - **`ProtectionChoiceScreen`** connects the view to the BLoC.
    - Navy app bar titled "Protection Choice".
    - Dispatches `ProtectionChoiceLoadRequested` when it opens.
    - Saves loaded data from a `BlocListener` into local state, as `benefits_screen.dart:156` does, because other tabs keep replacing the shared `MemberBloc` state.
    - Waits 250 ms after the last premium edit before dispatching `ProtectionPreviewRequested`.
  - **Each pet section shows:** the pet's photo (`pet_avatar.dart`), name and plan; "{remaining} of {wallet} left" formatted with `pesoFromCentavos` from `core/models/reimbursement.dart`; and "Insurance: not active".
  - **Calculator** (only for pets that are vested and whose plan hasn't expired):
    - A premium field (`mp_text_field.dart`) with tabular figures, accepting commas, parsed with `centavosFromPesoText`.
    - "Already used" is read-only and set to used + pending from the server.
    - Results are the six preview figures from the server.
  - **Pets that can't use it yet:**
    - Not vested: show the server's `membership_status_label` exactly as sent, and "₱0 available". No calculator.
    - Expired: show "Renew {pet}'s plan to use Protection Choice" and "₱0 available". No calculator.
  - **Disclaimers 1 and 2**, with the exact text from `contracts/ui-wording.md`.
  - **States:**
    - Loading: `mp_skeleton.dart`.
    - Error: "Couldn't load. Pull to retry", inside a `RefreshIndicator`.
    - Empty: "Add a plan to a pet to see Protection Choice", using `mp_empty_state.dart`.
  - **Style:** `theme.dart` tokens only, light mode only, touch targets at least 44×44, `staggered_reveal.dart` for the sections.
  - No apply, buy, pay or elect controls.
- [ ] T041 [US2] In `mobile/lib/features/member/screens/benefits_screen.dart`, add a "Protection Choice: coming soon" card below the `WalletPetCard` list.
  - Show it only when `context.read<MemberBloc>().protectionChoicePreviewEnabled` is true. Read the flag in `initState`, and add `MobileConfigLoaded` to `listenWhen` so a flag that arrives late is picked up.
  - Tapping it pushes `ProtectionChoiceScreen` inside `BlocProvider.value(value: bloc, …)`, like the `ReimbursementScreen` push near line 140.
  - Hidden by default and when the fetch fails.
- [ ] T042 [US2] Create `mobile/test/protection_choice_screen_test.dart`.
  - Pump `ProtectionChoiceView` inside `MaterialApp(theme: buildLightTheme())` with fixture data and no network, following `mobile/test/delete_account_screen_test.dart`.
  - Cases:
    - A Deluxe pet with `40000` used shows `"${pesoFromCentavos(50000)} of ${pesoFromCentavos(90000)} left"` and "Insurance: not active".
    - With an AC-5 preview, it shows applied `50000`, top-up `20000` and remaining `0`, formatted with `pesoFromCentavos`.
    - A pet that isn't vested shows its label and no premium field.
    - An expired pet shows the renew text.
    - An empty summary shows the empty state.
    - The error flag shows the retry text.
    - No visible text matches `\b(apply|buy|pay now|get covered)\b` (case-insensitive).
- [ ] T043 [US2] Document the new pattern in `mobile/CLAUDE.md`, in the same change (house rule):
  - The `protection_choice_preview_enabled` flag comes with `mobile-config` and is saved on `MemberBloc`, like `directProviderPaymentEnabled`.
  - The calculator runs only on the server (`/protection-choice/preview`).
  - The screen and view are split so the view can be widget-tested.
  - Money input is parsed as a string with `centavosFromPesoText`.
- [ ] T044 [US2] Run `cd mobile && flutter analyze && flutter test` (including `mobile/test/protection_choice_screen_test.dart`). Then run `flutter run` against dev on an Android device with the test accounts (quickstart step 6) and check:
  - Each pet section is correct.
  - The pending-claim pet fills in "already used" with that claim.
  - The not-vested and expired pets show their labels and ₱0.
  - The AC-5 inputs give the same answer as the website (SC-002).
  - There is no way to apply or pay.

**Checkpoint**: US1 and US2 each work on their own. Release 1 is complete in code.

---

## Phase 5: Release 1 Readiness (cross-cutting, spec Phase 1 only)

**Purpose**: Prove the switches, the wording and compatibility before the legal review.

- [ ] T045 Scan for banned phrases and check the disclaimers (SC-004). Record the result in `specs/001-protection-choice/checklists/release-1.md`.
  - Start the dev backend (`backend/run.ps1`) and turn the preview switch on. Then build the website against it:
    `cd website && NEXT_PUBLIC_BACKEND_URL=http://localhost:8000 NEXT_PUBLIC_API_URL=http://localhost:8000 npm run build`.
    Without these two settings the build reads the production backend, where the switch is off, so the page is built as a 404 and the scan finds nothing.
  - The task fails if `website/.next/server/app/protection-choice.html` is missing or doesn't contain disclaimer 1.
  - Then run this from the repo root:

    ```
    grep -rniE "you are insured|claim approved|no out-of-pocket|guaranteed coverage|metropaws insurance|buy insurance|get covered now" \
      website/app/protection-choice website/components/protection-choice website/app/page.tsx website/lib/protection-choice.ts \
      website/.next/server/app/protection-choice* website/.next/server/app/index.html \
      mobile/lib/features/member/screens/protection_choice_screen.dart mobile/lib/features/member/screens/benefits_screen.dart \
      mobile/lib/core/models/protection_choice.dart
    ```

    **Expected:** 0 matches. The scan stays on the Protection Choice files on purpose, because the claim screens legitimately contain other status wording.
  - Confirm all 4 disclaimers appear in the built `/protection-choice` HTML, and disclaimers 1 and 2 appear in `protection_choice_screen.dart`.
- [ ] T046 Check that everything is off by default (quickstart step 2). Record the results in `specs/001-protection-choice/checklists/release-1.md`.
  - On a freshly seeded **dev** database (`python -m scripts.seed`, after checking the banner):
    - `GET /settings/protection-choice` returns all `false`.
    - The preview route returns 404, and the member route returns 404.
    - The website shows no teaser and no page.
    - The app's Benefits hub shows no card.
- [ ] T047 Check that switching on works (quickstart step 3). Record the results in `specs/001-protection-choice/checklists/release-1.md`.
  - Turn the preview on from the website's admin Settings page.
  - The teaser, the `/protection-choice` page and the app card appear without a redeploy or an app release. Reopen the app so it fetches `mobile-config` again.
  - Turn it off again and confirm they disappear.
- [ ] T048 Check that an old app version still works (quickstart step 7). Record the result in `specs/001-protection-choice/checklists/release-1.md`.
  - Build the app from `main` in a separate worktree (`git worktree add ../metropaws-main main`) and run it against the dev backend with the new routes.
  - It must open, load `GET /settings/mobile-config` and show the Benefits hub.
- [ ] T049 [P] Update the File Responsibilities table in `backend/CLAUDE.md`:
  - Add `app/domain/protection_choice.py` (the only copy of the calculator; the switch keys) and `app/routers/protection_choice.py`.
  - Mention the three `protection_choice_*` switches next to `booking_enabled`.
- [ ] T050 [P] Collect every member-facing Release 1 string into `specs/001-protection-choice/legal-review-release-1.md` for the G1 wording review. That covers `wording.ts`, how-it-works, the FAQ, the teaser, the page headings, and the Dart strings in the screen and the card.
- [ ] T051 Run the SC-003 comprehension test with at least 5 people new to the feature, using a Vercel preview of `/protection-choice`, and record it in `specs/001-protection-choice/checklists/comprehension-test.md`.
  - Record in `specs/001-protection-choice/checklists/comprehension-test.md` whether each person says insurance is "not yet available" and "not sold by MetroPaws".
  - It passes when at least 4 of 5 do.

**Stop point for Release 1.** What follows is not a task to run: legal reviews the wording, the Board approves, and then the production deploy and turning on the switch in production happen only on Mario's explicit instruction.

---

## Phase 6: Live-Coordination Foundation (Blocking Prerequisites for US3, US4 and US5)

**Purpose**: The Release 2 tables, the status rules, the switch guard and the money path. Following the plan's delivery order, allocations and the `wallet_usage` change come first.

**⛔ BLOCKED**: Start only after T052 records the client's R9 decisions. Dev database only. Every Release 2 switch stays off.

- [ ] T052 Record the client's answers to research R9.1 (upgrade lock: option a or b) and R9.2 (insurer policy year against the pet's plan year) in `specs/001-protection-choice/research.md` §R9.
  - If the answers change the design, update `specs/001-protection-choice/data-model.md` too: the allocation `term_started_at` rule and `benefits_untouched`.
- [ ] T053 Add the Release 2 enums to `backend/app/models.py`, in the existing enum style:
  - `ProtectionProductType`: `pet_accident`, `pet_burial_cremation`
  - `InsurerChannel`: `webhook`, `manual`, `file_import`
  - `InsurerStatus`: `pending_review`, `active`, `suspended`, `terminated`
  - `ProtectionRequestStatus`: `received`, `referred`, `quoted`, `applied`, `underwriting`, `premium_pending`, `pending_verification`, `active`, `declined`, `cancelled`, `expired`, `suspended`
  - `ProtectionAllocationStatus`: `reserved`, `committed`, `reversal_pending`, `released`, `reversed`
  - `AssistanceCategory`: `general`, `documents`, `policy_status`, `renewal`, `complaint`
  - `AssistanceCaseStatus`: `open`, `in_progress`, `waiting_on_member`, `escalated_to_insurer`, `resolved`, `closed`
- [ ] T054 Add `Insurer` (table `insurers`, form F05) to `backend/app/models.py`. Quoted rules come from data-model.md.

  | Field | Rule |
  |---|---|
  | `id` | `gen_uuid` |
  | `name` | |
  | `ic_authority_ref` | str, "checked by hand before `active`" |
  | `product_types` | a list of `ProtectionProductType` values, stored the same way `Plan.features` is stored |
  | `channel` | `InsurerChannel` |
  | `webhook_secret_ref` | str, nullable: "the **name** of an environment variable, never the secret itself" |
  | `contract_start`, `contract_end` | date |
  | `status` | default `pending_review` |
- [ ] T055 Add `ProtectionRequest` (table `protection_requests`) and the append-only `ProtectionRequestEvent` (table `protection_request_events`) to `backend/app/models.py`.
  - Request fields:

    | Field | Rule |
    |---|---|
    | `reference` | unique, "like `PC-2026-<8 chars>`" |
    | `member_id`, `pet_id` | "the pet must belong to the member" |
    | `term_started_at` | "copy of `pets.plan_activated_at` when the request is made" |
    | `product_type` | `ProtectionProductType` |
    | `insurer_id` | nullable: "the insurer must be `active`" |
    | `status` | default `received` |
    | `premium_centavos` | int, nullable: "**taken from the insurer's quote only**, never from the member" |
    | `insurer_application_ref` | |
    | `policy_ref`, `policy_starts_on`, `policy_ends_on` | "all required before `active`" |
    | `evidence_url` | "required before `active`" |
    | `notice_version`, `consent_version` | str, "must equal the approved current versions" |
    | `confirmed_by` | fk admin user, nullable |
    | `confirmed_at` | |
    | `created_at` | |
  - Event fields: `request_id`, `from_status`, `to_status`, `actor_id`, `note`, `created_at`. It works like `ReimbursementEvent`, and rows are never edited.
- [ ] T056 Add `ProtectionAllocation` (table `protection_allocations`) and the append-only `ProtectionAllocationEvent` (table `protection_allocation_events`) to `backend/app/models.py`.
  - Allocation fields:

    | Field | Rule |
    |---|---|
    | `request_id`, `pet_id` | fk |
    | `term_started_at` | "must equal the pet's current `plan_activated_at`" |
    | `amount_centavos` | int, "> 0; worked out on the server as `min(remaining Emergency, premium)`", enforced with a `CheckConstraint` |
    | `status` | default `reserved` |
    | `proposed_by` | fk admin |
    | `approved_by` | nullable, "**must differ from `proposed_by`**" |
    | `payout_reference` | "required once `committed`" |
    | `reversal_requested_by` | fk admin, nullable: the admin who asks for a reversal |
    | `reversal_evidence_url` | str, nullable: the insurer's refund evidence; "required to ask for a reversal" |
    | `reversed_by` | fk admin, nullable: "**must differ from `reversal_requested_by`**" |
    | `idempotency_key` | str, unique |
    | `created_at` | |
  - Event fields: `allocation_id`, `from_status`, `to_status`, `actor_id`, `note`, `created_at`.
- [ ] T057 Add `AssistanceCase` (table `assistance_cases`, form F04) and the append-only `AssistanceCaseEvent` (table `assistance_case_events`) to `backend/app/models.py`.
  - Case fields:

    | Field | Rule |
    |---|---|
    | `reference` | unique |
    | `member_id` | |
    | `request_id` | fk, nullable |
    | `category` | `AssistanceCategory` |
    | `message` | Text, "at most 1,000 characters" |
    | `status` | default `open` |
    | `assigned_to` | fk admin, nullable |
    | `next_step` | str, nullable |
    | `created_at`, `updated_at` | |
  - `next_step` is a spec Key Entity field that is missing from data-model.md; add it there.
  - Event fields: the same as `ProtectionRequestEvent`.
- [ ] T058 [P] Add the Release 2 schemas to `backend/app/schemas/protection_choice.py` and re-export them from `backend/app/schemas/__init__.py`:
  - request create (`pet_id`, `product_type`, `notice_version`, `consent_version`) and out (with events)
  - status change
  - activate (`policy_ref`, `policy_starts_on`, `policy_ends_on`)
  - allocation out
  - approve (`payout_reference`)
  - reverse (`note`)
  - insurer create, update and out
  - case create (`category`, `message` with `max_length=1000`, optional `request_id`), admin case update (`status`, `assigned_to`, `next_step`) and case out
  - reconciliation out
- [ ] T059 [P] Add the fixtures `make_admin`, `make_insurer`, `make_protection_request` and `auth_headers(user)` to `backend/tests/conftest.py`, following the existing `make_member` and `make_pet` style.
- [ ] T060 Write the foundation tests in `backend/tests/test_protection_choice_release2.py`. They fail until T061 is done.
  - Every allowed status change in data-model.md passes.
  - Some disallowed ones raise `InvalidTransition`: `received → active`, `active → quoted`, `declined → referred`.
  - The switch guard returns 403 `"Protection Choice is not available yet"` to a member and 401 to an anonymous caller.
  - `new_reference("PC")` matches `^PC-\d{4}-[A-Z0-9]{8}$`.
- [ ] T061 Add the status rules, references and switch guard in `backend/app/domain/protection_choice.py` and `backend/app/routers/protection_choice.py`.
  - In `backend/app/domain/protection_choice.py`:
    - `REQUEST_TRANSITIONS`, exactly as data-model.md:
      - the main chain from `received` to `active`
      - `quoted` … `pending_verification` → `declined`
      - any status before `active` → `cancelled`
      - `active` → `expired`, `suspended` or `cancelled`
    - `assert_request_transition(current, target)`, which raises a domain `InvalidTransition`. Routers translate it to `409 INVALID_TRANSITION`.
    - `new_reference(prefix)`, following the `MP-<year>-<8>` receipt-number pattern.
    - `CURRENT_NOTICE_VERSION = None` and `CURRENT_CONSENT_VERSION = None`. They stay `None` until G4 approves the documents.
  - In `backend/app/routers/protection_choice.py`, a dependency factory `require_switch(key)` that returns 403 `"Protection Choice is not available yet"`. Routes list it **after** `require_member`, so anonymous callers still get 401.
  - T060 passes.
- [ ] T062 Add money-path tests to `backend/tests/test_protection_choice_release2.py`. They fail until T063 and T064 are done.
  - No double counting (quickstart 9): a Deluxe pet has ₱400 of approved Emergency claims; proposing against a ₱700 premium reserves `50000` and leaves a top-up of `20000`. A new ₱100 Emergency claim is then refused with "Insufficient Emergency balance".
  - Same person (quickstart 10): the proposer tries to approve → `SamePerson`.
  - Release (quickstart 11): releasing restores the earlier remaining amount.
  - Renewal (quickstart 13): renewing the pet starts a full pool, and the old allocation stays on the old `term_started_at`.
  - Repeat requests (quickstart 15): proposing with the same idempotency key twice gives one allocation and the same result.
  - Reversal: asking without an evidence file is refused; while the reversal is pending the amount still counts as used; the admin who asked can't confirm it (`SamePerson`); a different admin confirming restores the remaining amount.
  - Approving without a `payout_reference` is refused.
  - A pet that isn't vested, or whose plan has expired, is refused.
  - `backend/tests/test_reimbursement_utils.py` and `backend/tests/test_plan_term_utils.py` still pass.
- [ ] T063 Change `wallet_usage` in `backend/app/domain/reimbursement_utils.py`:
  - Also query `ProtectionAllocation` rows for the same `pet_id` with `term_started_at == pet.plan_activated_at`.
  - Add `reserved` amounts to `emg_pending`, and `committed` and `reversal_pending` amounts to `emg_used` (a reversal keeps counting until a second admin confirms it).
  - Lock that query with `with_for_update()` when `lock=True`.
  - The return shape `(prev_used, prev_pending, emg_used, emg_pending)` stays the same.
  - The R9 decision from T052:
    - Option (b): give `plan_term_utils.benefits_untouched` a path that leaves allocations out.
    - Option (a): leave it unchanged; T088 explains the upgrade lock to members.
- [ ] T064 Create `backend/app/domain/protection_allocations.py`.
  - **Functions** (at most 3 arguments each; pass `AllocationProposal(admin_id, idempotency_key)` as a dataclass):
    - `propose(db, request, proposal)`
    - `approve(db, allocation, approval)`, where approval carries `admin_id` and `payout_reference`
    - `release(db, allocation, admin_id)`: one admin is enough, because no money has left MetroPaws (FR-015)
    - `request_reversal(db, allocation, reversal)`, where reversal carries `admin_id`, `evidence_url` and `note`
    - `confirm_reversal(db, allocation, admin_id)`
  - **Rules:**
    - Every change takes the lock through `wallet_usage(..., lock=True)`.
    - The amount is worked out on the server as `min(remaining Emergency, request.premium_centavos)`.
    - Refuse when the pet isn't vested, its plan has expired, `premium_centavos` is null or nothing remains.
    - Refuse with the domain error `SamePerson` when `approved_by == proposed_by`; the route translates it to `409 SAME_PERSON`.
    - A reversal can be asked for only from `committed`, and needs an evidence file. It moves the allocation to `reversal_pending`. A different admin confirms it (`SamePerson` otherwise), which moves it to `reversed`.
    - Every change appends a `ProtectionAllocationEvent`. Past rows are never edited or deleted.
  - T062 passes.
- [ ] T065 [P] Teach account deletion about the new tables in `backend/app/domain/account_deletion.py`.
  - First add tests to `backend/tests/test_account_deletion.py`:
    - `protection_requests`, `protection_allocations` and all their events are kept, with the member anonymised.
    - `assistance_cases.message` is cleared.
  - Then update `backend/app/domain/account_deletion.py`.
  - Then update the kept and deleted lists in `website/app/delete-account/page.tsx` to match (house rule: the two lists stay in step).

**Checkpoint**: The tables exist on dev, and the money path is proven. Claims and premiums share one pool and one lock, a single peso can't be spent twice, and every commit needs two admins.

---

## Phase 7: User Story 3 - Member asks the Member Protection Desk for help (Priority: P2, gated)

**Goal**: Members send desk requests and follow their status. Staff receive, assign, update and close them.

**Independent Test**: With the desk switch on (dev), submit a case from a test member, handle it from an admin account, and confirm the member sees each status change and next step, and only their own cases.

**Can launch before US4**: the desk switch needs only G1, G6 and G7.

- [ ] T066 [P] [US3] Write `backend/tests/test_protection_desk.py`. The tests fail until T067 to T070 are done.
  - **Access:** desk switch off → 403 for a member and 401 for an anonymous caller.
  - **Creating a case:**
    - Creating a case returns a `PD-…` reference and an `open` status.
    - A `message` over 1,000 characters → 422.
    - An unknown `category` → 422.
    - A `request_id` that belongs to another member → 404.
  - **Following a case:**
    - The member's list contains only their own cases (US3 scenario 3).
    - The admin queue includes the case (scenario 1).
    - An admin `PATCH` of status, `assigned_to` or `next_step` appends an `AssistanceCaseEvent` and creates an in-app `Notification`.
    - The member's list then shows the new status and next step (scenario 2).
- [ ] T067 [US3] Add `notify_case_status(db, case)` to `backend/app/domain/protection_choice.py`. It creates an in-app notification and sends a best-effort email, and never raises, following `reimbursement_utils.notify_status`.
- [ ] T068 [US3] Add the member desk routes to `backend/app/routers/protection_choice.py`: `GET` and `POST /members/me/protection-choice/cases`.
  - Guards, in order: `require_member`, then `require_switch(DESK_ENABLED_KEY)`.
  - Members only ever see their own cases.
  - The reference comes from `new_reference("PD")`.
- [ ] T069 [US3] Create the admin module `backend/app/routers/admin/protection_choice.py` and include it in `backend/app/routers/admin/__init__.py`. It has:
  - `GET /admin/protection-choice/cases`, filtered by status.
  - `PATCH /admin/protection-choice/cases/{case_id}`, which updates status, `assigned_to` and `next_step`, appends an event and calls `notify_case_status`.
- [ ] T070 [US3] Add `protection_choice_desk_enabled: bool = False` to `MobileConfigOut` in `backend/app/schemas/settings.py` and to every `MobileConfigOut` dict in `backend/app/routers/settings.py`.
  - Regenerate `backend/tests/routes_snapshot.json`; the diff adds only the desk routes.
  - Run the full `python -m pytest`. T066 passes.
- [ ] T071 [P] [US3] Build the website admin desk page in `website/app/admin/(protected)/protection-choice/cases/`:
  - `website/app/admin/(protected)/protection-choice/cases/page.tsx` and `actions.ts`.
  - `website/components/admin/protection-cases-table.tsx`: the queue with a status filter, "assign to me", and updating the status and next step.
  - Add a "Protection Choice" entry to the admin navigation in `website/app/admin/(protected)/layout.tsx` (or the nav component it renders), linking to the cases page.
- [ ] T072 [P] [US3] App plumbing for the desk in `mobile/lib/core/`:
  - In `mobile/lib/core/constants/api_constants.dart`, add the `protectionCases` path.
  - In `mobile/lib/core/models/protection_choice.dart`, add an `AssistanceCase` model.
  - In `mobile/lib/core/services/api_service.dart`, add `fetchProtectionCases()` and `submitProtectionCase({required String category, required String message, String? requestId})`, and add `protectionChoiceDeskEnabled` to the `fetchMobileConfig()` record.
- [ ] T073 [US3] In `mobile/lib/features/member/bloc/member_{event,state,bloc}.dart`:
  - Add the events `ProtectionCasesLoadRequested` and `ProtectionCaseSubmitted`.
  - Add the states `ProtectionCasesLoaded`, `ProtectionCaseSubmitSuccess(reference)` and `ProtectionCaseFailure(message)`.
  - Save the desk flag the same way as the preview flag.
- [ ] T074 [US3] Add a "Member Protection Desk" section to `ProtectionChoiceView` and `ProtectionChoiceScreen` in `mobile/lib/features/member/screens/protection_choice_screen.dart`. It appears only when the desk flag is on.
  - A list of cases, each with its status and next step.
  - A new-request sheet with a category picker, a message field with a 1,000-character counter, and the warning "Don't include medical details".
  - After submitting, show the reference.
  - Add view tests for the section to `mobile/test/protection_choice_screen_test.dart`.
- [ ] T075 [US3] Document the desk flag and section in `mobile/CLAUDE.md`, then run `cd mobile && flutter analyze && flutter test`.

**Checkpoint**: The desk works end to end on dev with its switch on. US1 and US2 are unaffected.

---

## Phase 8: User Story 4 - Member chooses Protection Choice and is referred to the insurer (Priority: P2, gated)

**Goal**: A member records a choice for a named pet and product. Staff refer it to a licensed insurer and track each status. "Active" appears only with a confirmed insurer record and a second admin's confirmation.

**Independent Test**: On dev with a test insurer, record a choice, move it through each status and confirm that:
- "active" appears only after a policy reference, start and end dates, an evidence file and a different admin's activation;
- a decline releases any reservation;
- the member sees each status in the approved wording.

**Depends on**: Phase 6, and US2 (it extends T033's member route and T040's screen).

- [ ] T076 [P] [US4] Write `backend/tests/test_protection_requests.py`. The tests fail until T078 to T085 are done.
  - **Recording a choice:**
    - Requests switch off → 403.
    - `CURRENT_*_VERSION` still `None` → 409 "Protection Choice is not available yet".
    - A wrong notice or consent version → 409.
    - Plan expired → 409; Emergency Benefit not vested → 409.
    - A second open request for the same pet, product and term → 409.
    - Another member's pet → 404.
    - Success: status `received`, a `PC-…` reference, an event row, and the wallet unchanged (no money moves; scenario 1).
  - **Statuses and activation:**
    - An admin can move the request step by step up to `pending_verification`; an illegal move → `409 INVALID_TRANSITION`.
    - Activation is refused with 422 without `policy_ref`, the dates or the evidence.
    - Activation is refused with `409 SAME_PERSON` when the activating admin also proposed the allocation.
    - A valid activation sets `active` and fills `confirmed_by` and `confirmed_at` (scenario 2).
  - **Decline, top-up and cancel:**
    - A decline from `quoted` releases the reserved allocation and restores the remaining amount (scenario 3).
    - A premium above the remaining amount gives a reservation of the remaining amount, with the rest as a top-up (scenario 4).
    - A member can cancel before `active`, but not after.
  - **After a policy is active:**
    - An admin can move it `active → cancelled` and `active → expired`.
    - Reviewing a stored insurer event (`POST /admin/protection-choice/insurer-events/{event_id}/review`) records the admin and the note.
    - A refunded premium goes back to the pet only through the two-admin reversal (T064).
    - The member sees a policy past its `policy_ends_on` date as expired, even before an admin records it.
  - **What members see:**
    - The member's `GET /members/me/protection-choice` lists `requests[]` and shows policy fields only once the request is `active`.
    - Member A asking for member B's request id → 404.
- [ ] T077 [P] [US4] Write `backend/tests/test_insurer_events.py` (quickstart 16). Each of these is refused, with no database write before the signature check:
  - a bad signature (the same status the PayMongo webhook gives for a bad signature)
  - an `X-Timestamp` more than 5 minutes old
  - a repeated `event_id`
  - an insurer that isn't `active`, or whose `channel` isn't `webhook`
  - Also: `policy_issued` moves a request no further than `pending_verification`, never to `active`.
  - Also: a `lapsed`, `cancelled` or `refunded` event for an `active` request leaves it `active`, stores the event with no reviewer, and puts the request in the admin "to review" list.
- [ ] T078 [US4] Add the insurer registry routes to `backend/app/routers/admin/protection_choice.py`: `GET`, `POST` and `PATCH /admin/protection-choice/insurers`.
  - Moving an insurer to `status=active` is refused unless `ic_authority_ref` is set and today falls between `contract_start` and `contract_end`.
- [ ] T079 [US4] Add the member request routes to `backend/app/routers/protection_choice.py`:
  - `POST /members/me/protection-choice/requests` and `POST /members/me/protection-choice/requests/{request_id}/cancel`. Guards, in order: `require_member`, then `require_switch(REQUESTS_ENABLED_KEY)`.
  - Extend `pet_protection_summary` and the member `GET` with `requests[]` per pet. This is an addition, and policy fields appear only while the request is `active`.
  - A request that is `active` but past its `policy_ends_on` date is shown as `expired`. This is worked out when read, like `plan_status`.
- [ ] T080 [P] [US4] Add a `protection_evidence/` upload kind (jpeg, png, pdf) to `backend/app/storage.py`, following how `receipts/` is configured. Add it to the upload table in `backend/CLAUDE.md`.
- [ ] T081 [US4] Add the admin request routes to `backend/app/routers/admin/protection_choice.py`.
  - `GET /admin/protection-choice/requests` (the queue) and `GET /admin/protection-choice/requests/{request_id}` (detail with events).
  - `POST /admin/protection-choice/requests/{request_id}/status`:
    - Goes through `assert_request_transition`.
    - `referred` needs an `active` insurer.
    - `quoted` needs `premium_centavos` from the insurer's quote.
    - `declined` and `cancelled` call `protection_allocations.release` on any reserved allocation.
  - `POST /admin/protection-choice/requests/{request_id}/evidence`: a multipart `evidence` file, saved with `save_upload`.
  - `POST /admin/protection-choice/requests/{request_id}/activate`: needs `policy_ref`, both dates and the evidence, and the acting admin must not be the one who proposed the allocation. It sets `confirmed_by` and `confirmed_at`.
  - Every change appends a `ProtectionRequestEvent` with `actor_id`.
- [ ] T082 [US4] Add the allocation routes to `backend/app/routers/admin/protection_choice.py`:
  - `POST /admin/protection-choice/allocations`: the `Idempotency-Key` header is required (422 when missing), and the amount is worked out on the server.
  - `POST …/allocations/{allocation_id}/approve` (with `payout_reference`) and `…/release`.
  - `POST …/allocations/{allocation_id}/reverse`: multipart `evidence` (saved with `save_upload` under the `protection_evidence/` kind from T080) and a `note`.
  - `POST …/allocations/{allocation_id}/reverse/confirm`: by a different admin.
  - Each calls `backend/app/domain/protection_allocations.py`. Translate `SamePerson` to `409 SAME_PERSON` and the other domain errors to 409 with a plain-English `detail`.
- [ ] T083 [US4] Add `InsurerEvent` (table `insurer_events`) to `backend/app/models.py`, to block repeated insurer events and hold events for review:
  - Fields as in data-model.md (`insurer_events`): `insurer_id`, `event_id`, `request_id`, `event_type`, `received_at`, and the review fields `reviewed_by`, `reviewed_at` and `review_note`. Add a unique constraint on (`insurer_id`, `event_id`).
- [ ] T084 [US4] Create `backend/app/routers/insurer_events.py` with `POST /integrations/insurers/{insurer_id}/events`.
  - **Check before any database write**, following `verify_webhook_signature` in `backend/app/paymongo.py`:
    - Read the raw body.
    - Verify the HMAC-SHA256 of `timestamp + "." + raw_body` against `config.env(insurer.webhook_secret_ref)` with `hmac.compare_digest`.
    - Require `X-Timestamp` within 5 minutes, and refuse a repeated `event_id`.
  - **Effect, before `active`:** map `quoted`, `application_received`, `declined`, `policy_issued` and `cancelled` to status changes, going no further than `pending_verification`.
  - **Effect, once `active`:** `cancelled`, `lapsed` and `refunded` don't change the status. Any event that doesn't fit the request's current status is handled the same way: store it with no reviewer, so the request shows in the admin "to review" list.
  - **Review:** add `POST /admin/protection-choice/insurer-events/{event_id}/review` to `backend/app/routers/admin/protection_choice.py`. It records the reviewing admin and a note. Give the request queue (T081) a "to review" filter for requests with unreviewed events.
  - **Registration:**
    - Register the router in `backend/app/main.py`.
    - Add `"POST /integrations/insurers/{insurer_id}/events"` to `PUBLIC_SURFACE` in `backend/tests/test_auth_guards.py`, with a comment: signature-verified, like the PayMongo webhook.
  - Any secret env var name created later must also go into the `$renderEnvKeys` allowlist in `backend/deploy.ps1`.
- [ ] T085 [US4] Add `protection_choice_requests_enabled: bool = False` to `MobileConfigOut` in `backend/app/schemas/settings.py` and to every `MobileConfigOut` dict in `backend/app/routers/settings.py`.
  - Regenerate `backend/tests/routes_snapshot.json` and check that the diff adds only the US4 routes.
  - Run the full `python -m pytest`. T076 and T077 pass.
- [ ] T086 [P] [US4] App plumbing for requests in `mobile/lib/core/`:
  - In `mobile/lib/core/models/protection_choice.dart`, add `ProtectionRequestSummary` (status, insurer name, and the policy reference and dates only when active), and parse `requests[]` in `PetProtectionSummary`.
  - In `mobile/lib/core/services/api_service.dart`, add `submitProtectionRequest(...)` and `cancelProtectionRequest(requestId)`, and add `protectionChoiceRequestsEnabled` to the `fetchMobileConfig()` record.
  - In `mobile/lib/core/constants/api_constants.dart`, add the paths.
- [ ] T087 [US4] In `mobile/lib/features/member/bloc/member_{event,state,bloc}.dart`, add the submit and cancel events and states (`ProtectionRequestSubmitted`, `ProtectionRequestCancelled`, `ProtectionRequestSuccess`, `ProtectionRequestFailure`), and save the requests flag.
- [ ] T088 [US4] Extend `mobile/lib/features/member/screens/protection_choice_screen.dart`.
  - **Request status per pet**, using the exact `ui-wording.md` mapping:

    | Status | Shown as |
    |---|---|
    | `received` | "Insurance request received" |
    | `referred` | "Referred to licensed insurance partner" |
    | `quoted` to `pending_verification` | "Pending insurer confirmation" |
    | `active` | "Policy active, confirmed by {insurer}", with the policy reference and dates |
    | `declined` | "Not accepted by {insurer}. {Pet}'s Emergency Benefit is unchanged." |
    | `cancelled`, `expired`, `suspended` | Draft wording, added to `contracts/ui-wording.md` for legal review (it has none today) |
  - **"Choose Protection Choice" flow**, only when the requests flag is on and `CURRENT_*_VERSION` is set:
    1. Pick the pet and the product type.
    2. Notice: money put towards a premium can't also pay emergency claims.
    3. If T052 chose option (a), the upgrade-lock notice.
    4. The G4 notice and consent text.
    5. Submit.
  - Add view tests for every status mapping to `mobile/test/protection_choice_screen_test.dart`.
- [ ] T089 [US4] Document the requests flow in `mobile/CLAUDE.md`, then run `cd mobile && flutter analyze && flutter test`.

**Checkpoint**: The full referral flow works on dev through the API and the app. Admin pages for it come in US5.

---

## Phase 9: User Story 5 - Staff manage choices, referrals and the benefit ledger (Priority: P3, gated)

**Goal**: Admin pages for requests, allocations (one admin proposes, a different admin approves), insurers and the monthly reconciliation, plus role checks and audit checks.

**Independent Test**: With two admin accounts and one member account, confirm that:
- each role can do only its own tasks;
- every money movement needs two different admins;
- the monthly reconciliation balances to the centavo and lists every difference.

**Depends on**: US4 (the routes this phase puts screens on).

- [ ] T090 [P] [US5] Write `backend/tests/test_protection_reconciliation.py`.
  - For a month with claims and allocations across 2 pets, every pet row satisfies `claims used + claims pending + allocations reserved + allocations committed + remaining == emergency_wallet_centavos` for the term (SC-007).
  - Listed in `differences`:
    - a committed allocation with no insurer-confirmed policy
    - a committed allocation whose amount differs from the request's applied premium
  - A bad `month` → 422.
  - A member token → 403.
- [ ] T091 [P] [US5] Write `backend/tests/test_protection_roles.py`, the named check for SC-008 and FR-018.
  - Every `/admin/protection-choice/*` route returns 403 with a member token and 401 with none.
  - Member routes return 404 for another member's ids.
  - After a full happy path, every request, allocation and case change has an event row with `actor_id`.
- [ ] T092 [US5] Add `reconcile_month(db, month)` to `backend/app/domain/protection_allocations.py`, and `GET /admin/protection-choice/reconciliation?month=YYYY-MM` to `backend/app/routers/admin/protection_choice.py` (form F03).
  - The insurer records are the requests' confirmed insurer fields plus the stored `insurer_events`.
  - If the chosen insurer sends statement files (research R10), extend this after G3.
  - Regenerate `backend/tests/routes_snapshot.json` and run `python -m pytest`.
- [ ] T093 [US5] Build the website request pages in `website/app/admin/(protected)/protection-choice/requests/`:
  - `website/app/admin/(protected)/protection-choice/requests/page.tsx`: the queue, with a status filter and a "To review" filter for requests with unreviewed insurer events.
  - `website/app/admin/(protected)/protection-choice/requests/[id]/page.tsx`: the detail with event history, moving the status, uploading evidence, and activating. It shows who proposed the allocation and disables "Activate" for that admin. It also lists the request's insurer events, with a Review action for each unreviewed one.
  - Server actions in `website/app/admin/(protected)/protection-choice/requests/actions.ts`.
  - Components `website/components/admin/protection-requests-table.tsx` and `website/components/admin/protection-request-detail.tsx`.
- [ ] T094 [US5] Add the allocation actions to `website/components/admin/protection-request-detail.tsx` and `website/app/admin/(protected)/protection-choice/requests/actions.ts`:
  - Propose: the server action creates an `Idempotency-Key` with `crypto.randomUUID()` once per form submission.
  - Approve with a payout reference: hidden for the admin who proposed it.
  - Release.
  - Ask for a reversal, with an evidence upload and a note. A different admin confirms it; the Confirm button is hidden for the admin who asked.
- [ ] T095 [P] [US5] Create the insurer registry page (form F05): `website/app/admin/(protected)/protection-choice/insurers/page.tsx`, with `website/components/admin/protection-insurers-table.tsx`.
- [ ] T096 [P] [US5] Create the reconciliation page: `website/app/admin/(protected)/protection-choice/reconciliation/page.tsx`. It has a month picker, a per-pet table and a list of differences, and exports to XLSX with `website/lib/export.ts`.
- [ ] T097 [US5] Extend the "Protection Choice" admin navigation entry from T071 in `website/app/admin/(protected)/layout.tsx` (or its nav component) with Requests, Desk, Insurers and Reconciliation.
- [ ] T098 [US5] Run `cd website && npm run lint && npm run build`. Fix every error and warning in `website/app/admin/(protected)/protection-choice/` and `website/components/admin/`.

**Checkpoint**: All five stories work on dev, with every Release 2 switch still off in production.

---

## Phase 10: Polish & Go-Live Readiness (Release 2)

**Purpose**: End-to-end proof and hardening before anyone asks for gates G5 to G7 to be signed.

- [ ] T099 Run quickstart steps 8 to 17 on dev with two admin accounts. Record each result in `specs/001-protection-choice/checklists/release-2.md`.
- [ ] T100 [P] Rate-limit `POST /members/me/protection-choice/requests` and `POST /members/me/protection-choice/cases` in `backend/app/routers/protection_choice.py`, using `backend/app/domain/rate_limit.py` the same way `POST /wellness-checks` does.
- [ ] T101 [P] FR-020 and G6: in `specs/001-protection-choice/data-sharing.md`, list every pet and member field that leaves MetroPaws for an insurer, with the reason each is needed, for the DPO review.
- [ ] T102 [P] Update `backend/CLAUDE.md` with:
  - the Release 2 tables and modules
  - the `wallet_usage` change (allocations count in the Emergency pool)
  - the mandatory two-admin rule for allocations
  - the insurer webhook signature rule
- [ ] T103 Re-run the T045 banned-phrase scan with the Release 2 member-facing files added (the screen, the models and the desk sheet). Expect 0 matches. Record the result in `specs/001-protection-choice/checklists/release-2.md`.
- [ ] T104 Write the production rollout checklist in `specs/001-protection-choice/checklists/release-2.md`:
  - Creating the new tables in production (`create_all`) happens only on Mario's explicit go-ahead.
  - Each switch is turned on only with its gates signed, and with `gate_reference` recorded.
  - Production `create_all` and switching anything on are **not** tasks to run from this list.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: needs Setup. Blocks US1 and US2.
- **US1 (Phase 3)** and **US2 (Phase 4)**: need Phase 2 only. They don't depend on each other: the website and the app both use the preview route from Phase 2.
- **Release 1 Readiness (Phase 5)**: needs US1 and US2.
- **Live-Coordination Foundation (Phase 6)**: needs Phase 2 (the switch keys) and the client's R9 decision (T052). It does not need Phase 5, but in practice it follows the Release 1 legal review.
- **US3 (Phase 7)**: needs Phase 6. The app section extends US2's screen (T040).
- **US4 (Phase 8)**: needs Phase 6 and US2 (T033, T040).
- **US5 (Phase 9)**: needs US4, because it builds screens on US4's routes. Its desk navigation extends T071.
- **Polish (Phase 10)**: needs US3, US4 and US5.

### Inside each phase

- Tests are written first and must fail before the implementation (T005 → T006; T010 → T011 and T012; T031 → T032 and T033; T060 → T061; T062 → T063 and T064; T066 → T067 to T070; T076 and T077 → T078 to T085; T090 and T091 → T092).
- Backend order: domain, then schemas, then routes, then the routes snapshot, then the full suite.
- App order: constants and models, then `ApiService`, then BLoC, then screen, then widget test, then `mobile/CLAUDE.md`.
- `backend/app/models.py` is edited by T053 to T057 and T083 in sequence; none of them run in parallel.
- `backend/tests/test_protection_choice.py` is edited by T005, T010 and T031 in sequence.

### Gates (not code, but they block)

| Blocks | Needs |
|---|---|
| Turning the preview on in production | G1 wording approval (T050), Board approval, Mario's instruction |
| Phase 6 | The client's R9 decision (T052) |
| Turning the desk on in production | G1, G6, G7 |
| Turning requests on in production; setting `CURRENT_*_VERSION` | G1 to G7, including the G4 documents |

---

## Parallel Examples

### Phase 2: Foundational

```text
# After T006 (domain module), these touch different files:
T007 Create backend/app/schemas/protection_choice.py
T008 Add the flag to MobileConfigOut in backend/app/schemas/settings.py
T009 Add 3 defaults in backend/scripts/seed.py
T015 Website admin actions in website/app/admin/(protected)/settings/actions.ts
```

### User Story 1: Website

```text
# After T017 (shape), all in different files:
T018 website/lib/peso.ts
T019 website/lib/api.ts
T020 website/lib/protection-choice.ts
T021 website/components/protection-choice/wording.ts
T022 website/components/protection-choice/emergency-amounts.tsx
T024 website/components/protection-choice/how-it-works.tsx
T025 website/components/protection-choice/protection-faq.tsx
T026 website/components/protection-choice/coming-soon-teaser.tsx
```

### User Story 2: App, alongside US1

```text
# A backend developer runs T031 → T034 while a Flutter developer starts:
T035 mobile/lib/core/constants/api_constants.dart
T036 mobile/lib/core/models/protection_choice.dart
# US1 (website) can run alongside both.
```

### User Stories 3 to 5

```text
# After T070 (desk backend done):
T071 Website admin desk page
T072 App plumbing for the desk
# After T085 (US4 backend done):
T086 App plumbing for requests, alongside US5's T090, T091, T095 and T096
```

---

## Implementation Strategy

### MVP first (US1 only)

1. Phase 1, Setup (T001 to T004).
2. Phase 2, Foundational (T005 to T016). This blocks both P1 stories.
3. Phase 3, US1 website (T017 to T030).
4. **Stop and validate:** run T030, and put a Vercel preview in front of the client. The switch stays off in production.

### Release 1 (spec Phase 1)

1. Add US2 (T031 to T044) and validate it on an Android device.
2. Phase 5 readiness (T045 to T051): wording scan, switch checks, compatibility, legal pack, comprehension test.
3. Hand over for G1 legal review and Board approval. The production deploy and switch-on happen only on Mario's explicit instruction.

### Release 2 (spec Phase 2), one increment at a time on dev

1. T052 (the client's R9 decision), then the Phase 6 money path, proven by tests.
2. US3 desk. It can go live first, because it needs only G1, G6 and G7.
3. US4 requests and referral.
4. US5 staff pages and reconciliation.
5. Phase 10 polish. Go-live needs G1 to G7 signed.

---

## Notes

- [P] tasks touch different files and depend on no unfinished task.
- The [Story] label ties each task to its user story.
- Commit after each task or logical group. Each commit must leave `python -m pytest`, `flutter test` and `npm run lint` green for the project it touches.
- Never edit `backend/tests/data/protection_choice_cases.json` directly. Change the master in `contracts/` and copy it again.
- Avoid vague tasks, two tasks editing the same file at the same time, and dependencies between stories that break their independence.
