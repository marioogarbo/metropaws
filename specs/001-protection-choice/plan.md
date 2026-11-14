# Implementation Plan: MetroPaws Protection Choice

**Branch**: `001-protection-choice` | **Date**: 2026-11-04 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-protection-choice/spec.md`, the client's Rev. 0 starter ZIP (review in [research.md](./research.md) §R0) and this repo at `main` `0ea9309`.

## Summary

MetroPaws wants members to be able to put part of each **pet's Emergency Benefit** towards **pet accident** or **pet burial/cremation** cover from a licensed insurer. MetroPaws acts only as coordinator.

The client's starter ZIP gets the rules right, but it is built on the wrong technology (React Native and plain HTML) and the wrong benefit model (per member instead of per pet). So the work is to rebuild it inside this monorepo, reusing what already exists: the `plans` table, the per-pet Benefit Wallet, `app_settings` switches, the Benefits hub and the admin portal.

- **Phase 1 (build now, switched off until legal approves the wording):**
  - backend: one server-side calculator and a read-only per-pet summary
  - website: a "coming soon" page with the calculator
  - app: a Protection Choice card on the Benefits hub
  - Nothing can be bought or applied for.
- **Phase 2 (design only):** requests, insurer referrals, premium allocations inside the existing Emergency pool (two admins needed to commit), a help desk and reconciliation. All of it stays off until gates G1 to G7 are signed (see [reference/PRODUCTION_RELEASE_GATES.md](./reference/PRODUCTION_RELEASE_GATES.md)).

## Technical Context

**Language/Version**:

- Backend: Python + FastAPI (versions pinned in `backend/requirements.txt`; don't loosen the pins)
- Website: TypeScript + Next.js 15 (App Router) + React 19
- App: Dart + Flutter

**Primary Dependencies**:

- Backend: SQLAlchemy, PostgreSQL on Supabase, and the existing `storage.save_upload`
- Website: Tailwind v4, shadcn/ui, lucide-react, sonner
- App: `flutter_bloc`, `http`, `flutter_secure_storage`

**No new dependencies in any project.** In the app, adding one is a hard stop that needs approval.

**Storage**:

- Phase 1: 3 `app_settings` rows, no new tables.
- Phase 2: `insurers`, `protection_requests` (+ events), `protection_allocations` (+ events), and `assistance_cases` (+ events). The new tables are created by `create_all`. The one change to existing logic is `wallet_usage`; there are no column changes, so no `migrate.py` step is expected.

**Testing**:

- Backend: pytest, using the shared case file, plus a regenerated `tests/routes_snapshot.json`
- App: `flutter test` (a widget test for the new screen)
- Website: `npm run lint` and `npm run build`, plus manual and screenshot checks (there is no website test tool, by design: R4)

**Target Platform**:

- Render (backend), Vercel (website), Android (app; iOS shares `lib/`)

**Project Type**:

- Polyglot monorepo; this is an extension inside 3 existing projects

**Performance Goals**:

- A calculator result within about 300 ms on a warm backend, with a loading state shown during a Render cold start
- No extra API call on app start-up: the flag rides on the existing `mobile-config` call

**Constraints**:

- Gates G1 to G7.
- Dev database only (`.claude/settings.json` guard).
- Integer centavos.
- Prices are never worked out in the website or app.
- Every switch defaults to off.
- Old app versions must keep working (only additions to JSON).
- No premiums through PayMongo.

**Scale/Scope**:

- Small membership base: 3 plans, Emergency pools of ₱300 to ₱1,500 per pet.
- Phase 1 is about:
  - backend: 1 domain module and 3 routes
  - website: 1 page, about 4 components and 1 admin toggle
  - app: 1 screen, 1 card, and BLoC events and states

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the blank template. Until `/speckit-constitution` is run, this plan is checked against the release gates and the repo's own non-negotiables (the three project `CLAUDE.md` files):

| Gate / rule | Phase 1 | Phase 2 |
|---|---|---|
| G1 Legal clearance | ✅ Information only. Switch off until the wording is approved. | ⛔ Blocked until written clearance (R12) |
| G2 Insurer and product checked | ✅ No product named | ⛔ Blocked |
| G3 Signed insurer agreement | ✅ Not needed | ⛔ Blocked |
| G4 Member documents (F01, Agreement addendum, consent) | ✅ Not needed | ⛔ Blocked; version-stamped like `CURRENT_AGREEMENT_VERSION` |
| G5 Finance controls | ✅ No money moves | ✅ Designed: one pool, one lock, two admins, idempotency keys |
| G6 Privacy/security | ✅ Read-only; existing JWT and `require_member` | ✅ Designed; account-deletion rules extended |
| G7 Staff readiness, Board approval | ✅ Board approves turning on the Phase 1 switch | ⛔ Blocked |
| Integer centavos; server decides money | ✅ Single domain module | ✅ |
| Never "active" without insurer evidence | ✅ Always "not active" | ✅ Evidence plus a second admin |
| Dev database only; no `create_all` on production | ✅ No new tables | ✅ The production table rollout needs Mario's explicit go-ahead |
| App: no new BLoC or dependency; tokens only | ✅ `MemberBloc`, `theme.dart` | ✅ |
| Website: Tailwind/shadcn, `/impeccable`, clean-code rules | ✅ | ✅ |
| Old apps unaffected | ✅ Additions only | ✅ |

**Result:** Phase 1 **passes**. Phase 2 is **designed but blocked** by G1 to G4 and G7. That is expected, not a violation: Phase 2 code may be built and tested on dev behind switches that stay off.

*Re-check after design* ([data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)): no new violations. One trade-off is recorded in research R9: an allocation counts as "used", so it blocks a mid-term upgrade.

## Project Structure

### Documentation (this feature)

```text
specs/001-protection-choice/
├── spec.md
├── plan.md                 # this file
├── research.md             # R0 = review of the client's ZIP
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── calculator-cases.json
│   └── ui-wording.md
├── checklists/requirements.md
├── reference/              # the ZIP's release gates, integration spec and handoff
└── tasks.md                # next: /speckit-tasks
```

### Source Code (Phase 1 files; Phase 2 is listed in data-model.md and contracts/api.md)

```text
backend/
├── app/domain/protection_choice.py            # NEW: the only copy of the calculator (centavos)
├── app/schemas/protection_choice.py           # NEW (+ re-export in app/schemas/__init__.py)
├── app/routers/protection_choice.py           # NEW: GET /protection-choice/preview, GET /members/me/protection-choice
├── app/routers/settings.py                    # + GET /settings/protection-choice, PUT /admin/settings/protection-choice,
│                                              #   + protection_choice_preview_enabled in /settings/mobile-config
├── app/schemas/settings.py                    # + fields (additions only)
├── app/main.py                                # register the new router
├── scripts/seed.py                            # + 3 app_settings defaults ("false"), insert only if missing
└── tests/
    ├── data/protection_choice_cases.json      # copy of contracts/calculator-cases.json
    ├── test_protection_choice.py              # NEW
    └── routes_snapshot.json                   # regenerated

website/
├── app/protection-choice/page.tsx             # NEW (hidden while the switch is off)
├── app/page.tsx                               # + teaser after the pricing section (switch-gated)
├── components/protection-choice/              # NEW: coming-soon-teaser, emergency-amounts, allocation-calculator,
│                                              #      how-it-works, protection-faq
├── lib/api.ts                                 # + getProtectionChoicePreview, getProtectionChoiceSettings
└── app/admin/(protected)/settings/            # + Protection Choice toggle (Phase 1 switch only)

mobile/
├── lib/core/constants/api_constants.dart      # + 2 paths
├── lib/core/models/protection_choice.dart     # NEW: PetProtectionSummary, ProtectionPreview
├── lib/core/services/api_service.dart         # + fetchProtectionChoice(), fetchProtectionPreview(); mobile-config record + flag
├── lib/features/member/bloc/member_{bloc,event,state}.dart   # + ProtectionChoice* events and states (no new BLoC)
├── lib/features/member/screens/benefits_screen.dart          # + card (switch-gated)
├── lib/features/member/screens/protection_choice_screen.dart # NEW
├── test/protection_choice_screen_test.dart    # NEW
└── CLAUDE.md                                  # document the pattern (house rule)
```

**Structure Decision**: Build inside `backend/`, `website/` and `mobile/` of this monorepo. The client's ZIP is **not** added to the repo. Its three docs are kept under `specs/001-protection-choice/reference/`, and its prototype stays in Downloads as a visual reference only.

## Delivery Order

1. **Backend, Phase 1** (dev database): domain module and tests first, then routes, settings, seed and the routes snapshot.
2. **Website, Phase 1:** run `/impeccable shape`, then build. Then lint, build, and screenshot at 390 and 1440 px. Deploy as a Vercel preview.
3. **App, Phase 1:** screen, card and BLoC, then `flutter test`, then a dev build on an Android device.
4. **Legal reviews the Phase 1 wording.** Board approval, then production deploy, then turn the switch on. The production deploy and any production change are done only on Mario's explicit instruction.
5. **Client decisions for Phase 2:** research R9 (upgrade lock, policy year against plan year) and R12 (legal questions).
6. **Phase 2 on dev**, with switches kept off: allocations and the `wallet_usage` change first (the money path), then requests, the help desk, the admin pages, then the insurer adapter.
7. **Go-live** only with G1 to G7 signed.

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| `wallet_usage` counts protection allocations (Phase 2) | One Emergency pool, so no double counting | A separate ledger would give two "remaining" figures, and the Emergency pool has drifted before |
| Calculator is a server call, not client maths | One copy of a money rule; follows the house rule "prices are never worked out in the website or app" | Client copies need 3 implementations, and the website has no test tool |
