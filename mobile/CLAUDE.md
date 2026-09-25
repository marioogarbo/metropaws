# CLAUDE.md — MetroPaws Mobile (Flutter)

AI coding-agent instructions for this directory. MUST read this entire file before writing or modifying any mobile code.

---

## PRIME DIRECTIVES

### Filesystem Scope

MUST ONLY write code inside `lib/`, `assets/`, `pubspec.yaml`, `android/app/src/`, and `ios/Runner/`. NEVER touch infrastructure, CI, or build files. `ios/Runner.xcodeproj/project.pbxproj` is a build file — bundle id, deployment target and device family are set there, so changing one is a hard stop, not routine work.

### Hard Stops — Stop and ask the user before any of these:

- Deleting any file
- Adding a new dependency to `pubspec.yaml`
- Changing the BLoC routing structure
- Modifying `AuthStorage` key names (key changes break stored tokens in production)

### Immutable Rules

- MUST update this file whenever you discover something future LLMs should know — new patterns, architectural decisions, gotchas, routing changes. Write it here so it isn't rediscovered the hard way.
- NEVER hardcode colors, font sizes, or spacing values in widgets — all design tokens come from `theme.dart` via `Theme.of(context)`.
- NEVER store sensitive data (token, user info) outside `flutter_secure_storage` — no `SharedPreferences`, no plain files.
- NEVER add features, abstractions, or files beyond what was explicitly requested.
- NEVER call `http` directly from a BLoC or widget — all HTTP goes through `core/services/api_service.dart`.
- NEVER use `setState` for feature-level state — use BLoC.
- NEVER hardcode the API base URL anywhere except `core/constants/api_constants.dart`.
- NEVER add direct database calls or SQL — all data comes through the FastAPI backend.
- NEVER copy credentials from `backend/.env` into mobile code.
- NEVER create a new BLoC for something that belongs in an existing feature BLoC.

> **Design Context:** Full brand personality, design tokens, principles, and mobile layout guidelines are in [`mobile/.impeccable.md`](.impeccable.md) — the file in THIS directory. MUST read that file before generating any UI or making design decisions. Do NOT reference the root project `.impeccable.md` or `website/.impeccable.md` for design decisions in this project.

---

## Backend Project Reference

The FastAPI backend lives at `C:\Users\mario\Documents\mario\Projects\metropaws\backend\`.
MUST read `backend/CLAUDE.md` before modifying any API call or data model assumption.

| Setting                 | Value                                                               |
| ----------------------- | ------------------------------------------------------------------- |
| **Production base URL** | `https://metropaws-backend.onrender.com`                            |
| **Local dev base URL**  | `http://10.0.2.2:8000` (Android emulator) / `http://localhost:8000` |
| **Auth algorithm**      | HS256 JWT — token expires in 10080 min (7 days)                     |
| **Database**            | PostgreSQL via Supabase (connection managed by backend only)        |
| **File uploads**        | Served from `BASE_URL/uploads/` — pet photos, vax cards             |

Key backend files to cross-reference when changing API contracts:

- `backend/app/schemas/` — all request/response shapes (Pydantic models), one module per subject
- `backend/app/models.py` — ORM table definitions / DB schema
- `backend/app/routers/auth.py` — `/register`, `/login`, `/me`, forgot/reset password
- `backend/app/routers/members.py` — member profile CRUD
- `backend/app/routers/pets.py` — pet CRUD + photo/vax card uploads
- `backend/app/routers/admin/services.py` — QR scan, service deployment, service assignment, logs

> **NEVER copy credentials from `backend/.env` into mobile code.** Base URL goes in `core/constants/api_constants.dart` only.

---

## Website Project Reference (Design Source of Truth)

The Next.js website lives at `C:\Users\mario\Documents\mario\Projects\metropaws\website\`.
The website and mobile app share the **same brand, design tokens, and UX principles** — use the website as the design reference when building or reviewing mobile UI.

Key design reference files:

- `website/CLAUDE.md` — Website-specific AI instructions and constraints

> **Design source of truth for mobile:** Use `mobile/.impeccable.md` (this directory) — NOT `website/.impeccable.md`. The mobile file already contains all shared tokens and principles adapted for Flutter.

### Shared Design Tokens (sourced from `mobile/.impeccable.md`)

| Token          | Value     | Usage                                      |
| -------------- | --------- | ------------------------------------------ |
| `--navy`       | `#263258` | Primary — CTAs, branding, trust signals    |
| `--gold`       | `#b89a3e` | Accent — highlights, delight moments       |
| `--surface`    | `#f8f7f4` | Page/scaffold background — warm near-white |
| `--text`       | `#1a1e32` | Body text — near-black navy, high contrast |
| `--navy-light` | `#eef0f8` | Hover states, tag backgrounds              |
| `--gold-light` | `#fbf6e9` | Soft gold fills, warning surfaces          |
| `--grey`       | `#8b8fa8` | Secondary/muted text, placeholders         |
| `--grey-light` | `#e8eaf2` | Borders, dividers, subtle fills            |

**Fonts:** `Montserrat` throughout — ExtraBold (800) display, Bold (700) headings, SemiBold (600) labels/UI, Regular (400) body. Loaded via `google_fonts` package, **served from BUNDLED assets** in `assets/fonts/` (Latin-subset weights 400/500/600/700/800, named `Montserrat-Regular/Medium/SemiBold/Bold/ExtraBold.ttf`). google_fonts auto-detects these from the asset manifest and uses them instead of fetching over the network on first launch (no fallback-font flash, no dependency on Google's servers). Runtime fetching is left ENABLED as a safety net. To hard-guarantee offline-only, add `GoogleFonts.config.allowRuntimeFetching = false;` in `main()` — but verify glyph rendering on a real device first. If you add a `GoogleFonts.<family>()` call with a new weight, bundle that weight too or it will silently fetch.

**Border radius:** Cards `16px`, buttons `12px`, chips `full`

**Elevation:** Subtle only — no harsh drop shadows

### Shared UX Principles

1. **Pet as Hero** — Every screen centers the pet (name, photo, breed, sessions). Owner is supporting cast.
2. **Delight Key Moments** — Registration success, QR scan + service deploy, and viewing sessions deserve joyful treatment.
3. **Accessible Warmth** — 44×44px minimum touch targets, no low-contrast text, warmth through color/copy not legibility sacrifices.
4. **Graceful Confidence** — Every error, empty, and loading state must feel considered — never raw.

> **Mockup Override Rule:** If reference mockups feature dark mode, glowing effects, gradient text, or any palette outside the tokens above — ignore that styling. Translate layout into the light-mode design system defined here.

---

## Brand Assets

Official and updated brand assets live at `C:\Users\mario\Documents\mario\Projects\metropaws\updated-assets\`.
MUST use assets from this folder — they supersede anything currently in `assets/images/`.

| File                                           | Usage                                                             |
| ---------------------------------------------- | ----------------------------------------------------------------- |
| `Metro Paws Logo 13.04.2026 Curves-01 PNG.png` | Primary logo (full color, transparent bg) — preferred for app use |
| `Metro Paws Logo 13.04.2026 Curves-02 PNG.png` | Secondary logo variant                                            |
| `Pet Care Dog.png`                             | Hero/onboarding illustration (transparent bg)                     |
| `Pet Care with Text.jpg`                       | Hero image with tagline — login/register backgrounds              |
| `Pet Care No Text.jpg`                         | Clean hero image without text — use where copy is overlaid        |
| `Digital ID.jpg`                               | Digital member ID visual reference                                |
| `Founding 50.jpg`                              | Founding 50 members campaign asset                                |

> When updating `assets/images/`, MUST copy files from `updated-assets/`. NEVER rename or modify the originals.

---

## iOS Platform (added 2026-09-07, branch `ios-integration`)

**There is nothing to "port". Flutter builds `lib/` for both platforms** — every
screen in this app already compiles and runs on iOS unchanged. The work was
platform scaffolding plus the Android-shaped assumptions in the Dart, not a
second UI. Do NOT create iOS variants of existing screens.

**Two operational guides exist — read them before re-deriving any of this.**
They live ONLY as typeset PDFs under `Desktop\Briefs\MetroPaws\`: document 02
covers creating the Apple organization account (the client's task), document
03 covers Xcode setup, the build, TestFlight and App Store review (the
developer's). Their editable Markdown is that folder's `_source\` and is the
source of truth — edit it and re-render, never hand-edit a PDF. Copies used to
sit in `mobile/docs/` as well; they were deleted 2026-09-12 because the same
content in two places drifts. See `context/features/ios-distribution.md` for
the paths and the re-render command.

**`ios/Runner/PrivacyInfo.xcprivacy` exists but is NOT yet in the Xcode target.**
Apple requires the manifest inside the built bundle, and adding the file to the
repo does not add it to `Copy Bundle Resources` — that is a one-time drag in
Xcode, described in the release guide as stage A2. Its
`NSPrivacyCollectedDataTypes` must stay in step with the App Store Connect
privacy answers; a mismatch between the two is the most common privacy
rejection. `NSPrivacyAccessedAPITypes` declares UserDefaults defensively and
must be reconciled against Apple's post-upload ITMS email, which is the only
authoritative list.

**You cannot build iOS on Windows.** The main dev machine is Windows; compiling,
the simulator, `pod install`, archiving and uploading all require macOS with
Xcode. `flutter create --platforms=ios` and every file edit below work fine
here — the build does not. First run on a Mac:

```bash
cd ios && pod install        # Podfile.lock is committed (2026-09-25)
cd .. && flutter build ios --dart-define=ENV=prod
```

**First Mac build (2026-09-25, Xcode 27 / iOS 27 simulator): it builds and runs.**

- **`mobile_scanner` MUST stay on v7+.** v6 pulls in Google ML Kit, which ships
  no arm64 simulator slice, so the whole app is built x86_64-only and iOS 26+
  simulators on Apple Silicon refuse to install it ("MetroPaws Needs to Be
  Updated"). v7 uses Apple Vision on iOS instead — no ML Kit, smaller binary,
  and it is pulled in via Swift Package Manager, not CocoaPods. The API this app
  uses (`MobileScannerController()`, `onDetect`, `toggleTorch`) is unchanged.
- **The simulator window app is `DeviceHub.app`** in Xcode 27
  (`/Applications/Xcode.app/Contents/Applications/`) — there is no
  `Simulator.app` any more.
- Simulator test loop against the dev backend (debug defaults to localhost):

```bash
flutter build ios --simulator --debug --dart-define=ENV=dev
xcrun simctl install booted build/ios/iphonesimulator/Runner.app
xcrun simctl launch booted com.metropaws.mobile
```

| Setting | Value | Where |
|---|---|---|
| Bundle identifier | `com.metropaws.mobile` (matches the Android `applicationId`) | `project.pbxproj` |
| Deployment target | iOS 15.5 (raised from 13.0 by the first `pod install`, 2026-09-25) | `project.pbxproj` |
| Device family | **iPhone only** (`TARGETED_DEVICE_FAMILY = "1"`) | `project.pbxproj` |
| Orientation | Portrait only | `Info.plist` |
| Version | `CFBundleShortVersionString` / `CFBundleVersion` come from `pubspec.yaml` | automatic |

- **iPhone-only and portrait-only are deliberate.** The design is single-column
  with 28–48sp display type and a floating nav capsule; there is no landscape or
  tablet layout. Claiming iPad support means Apple reviews it on an iPad and
  rejects what it finds.
- **`UIUserInterfaceStyle = Light` is load-bearing, not decoration.**
  `main.dart` pinning `themeMode: ThemeMode.light` only governs what Flutter
  paints. Without this key a member whose iPhone is in dark mode gets dark
  NATIVE surfaces over the cream UI — the keyboard, the text-selection menu,
  share sheets and the system photo picker. This makes iOS itself agree with the
  app's one theme.
- **`UIViewControllerBasedStatusBarAppearance` MUST stay `true`.** Flutter drives
  status-bar icons through the view controller, so `false` silently breaks every
  `AnnotatedRegion<SystemUiOverlayStyle>` — the light icons the auth screens
  force over their photo header, and the dark ones `payment_result_screen`
  forces over its cream top. Some Flutter tooling (`flutter_native_splash`)
  writes `false` here; don't let it.
- **`CFBundleURLTypes` registers the `metropaws` scheme** — the iOS counterpart
  of the AndroidManifest intent-filter. Without it the PayMongo return page has
  nothing to open and a member who just paid is stranded in Safari. Note the
  return page sets `window.location.href` on load, which iOS Safari often blocks
  without a user gesture; the page's visible "Return to MetroPaws" link is the
  real path on iOS, and the 3s client poll covers it either way.
- **Permission strings:** `NSCameraUsageDescription` (mobile_scanner QR +
  image_picker camera) and `NSPhotoLibraryUsageDescription` (image_picker,
  file_picker). No microphone key — nothing records. No
  `LSApplicationQueriesSchemes` — every `launchUrl` call is `https`, with no
  `tel:` or `mailto:` anywhere.
- **`ITSAppUsesNonExemptEncryption = false`** skips the export-compliance
  question on every TestFlight upload.
- **The launch screen is navy with the white logo**, not the template's white.
  `LaunchScreen.storyboard` paints `#263258` (= `AppColors.navy`, what
  `_SplashScreen` uses) and centres `LaunchImage` at 180pt — the same width
  `_SplashScreen` draws it — with a `centerY` **multiplier of 0.836** so the
  logo sits above centre where Flutter will draw it, instead of jumping ~70pt
  when the engine takes over. That ratio was derived from the Dart layout, not
  measured on glass: **verify it on a device.**
- **App icons come from the same `app_icon_navy.png` as Android** with
  `remove_alpha_ios: true` (App Store Connect rejects an icon carrying an alpha
  channel at all). The emblem fills ~49% of the tile — that is the client's
  locked framing, confirmed after a bigger shield was rejected as "too big", and
  iOS adds no inset of its own, so the iPhone icon matches Android exactly. Do
  NOT scale it up to "fill the tile" without asking.
- **`flutter create` overwrites `.metadata` platform entries.** It replaced the
  `web` entry with `ios` rather than adding it; the `web` line had to be put
  back by hand. Check that diff after any `flutter create`. It also drops a
  template `test/widget_test.dart` that references a non-existent `MyApp` and
  breaks `flutter test`.
- **iOS renders on Impeller, always.** Skia was removed from the iOS backend in
  Flutter 3.29 and `FLTEnableImpeller` no longer works, so the
  `EnableImpeller=false` meta-data in the AndroidManifest has no iOS
  counterpart. This app's UI has therefore never been rendered by Impeller. The
  things to look at first on device are exactly the ones Impeller draws
  differently: the nav capsule's two-layer shadows, the three tier gradients,
  and `_CardWatermark`'s 6%-alpha paw emboss.
- **The `₱` gap looks different on iOS.** The bundled Montserrat subsets don't
  carry U+20B1, so every peso figure falls through to the platform font — Roboto
  on Android, SF Pro on iOS. The Home card's 20sp ExtraBold balance is where
  it shows. Same fix (re-subset the five TTFs), now visible on two platforms.
- **`PopScope(canPop: false)` disables the iOS edge swipe-back.** It is used on
  `add_pet_screen` and `reimbursement_screen` to guard an in-progress form, and
  on iPhone that makes the app-bar back arrow the ONLY way out. Both screens do
  render one (`add_pet` an explicit `BackButton`, `reimbursement` the automatic
  leading), so nothing is trapped — but if you add a third `canPop: false`
  screen, check its arrow exists before shipping to iOS.

---

## Architecture at a Glance

```
Widget (UI) → BLoC (event) → ApiService (HTTP) → FastAPI Backend
                    ↓
             BLoC (state) → Widget rebuilds
                    ↓
          AuthStorage (secure token read/write)
```

**One BLoC per feature.** No cross-feature BLoC dependencies. Shared state (auth token, current user role) lives in `AuthStorage` and is read directly by `ApiService`.

---

## File Responsibilities

| File                                     | What it owns                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `lib/main.dart`                          | App entry point, `MaterialApp`, initial route, BLoC providers                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `lib/theme.dart`                         | `ThemeData` — all colors, typography, component themes. Single source of truth for design tokens.                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `core/constants/api_constants.dart`      | Base URL and all endpoint path strings                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `core/models/`                           | Pure Dart data classes — `fromJson` / `toJson` only, no business logic                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| `core/services/api_service.dart`         | All HTTP calls using `http` package. Attaches Bearer token from `AuthStorage`.                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| `core/services/auth_storage.dart`        | Read/write JWT token and role via `flutter_secure_storage`. Carries BOTH `aOptions` and `iOptions` — iOS uses `first_unlock_this_device` (readable after the first unlock, never restored onto a different phone from a backup) with `synchronizable: false` (never through iCloud Keychain). **iOS Keychain items outlive app deletion**, unlike Android's Keystore data, so a delete-and-reinstall comes back signed in; `AuthBloc._onCheck` validates the token and clears it on 401/403/404, but only for role `member`, so an admin/clinic reinstall can return on a stale session.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `core/widgets/mp_button.dart`            | Shared primary button component                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `core/widgets/mp_text_field.dart`        | Shared text input component. Optional `suffixText:` (a unit printed inside the field — keeps "kg" out of the label), `helperText:`, `textCapitalization:`, and `autovalidateMode:` (set validation timing PER FIELD — never on the enclosing `Form`, see the guardrail below). Optional `style:` override (null everywhere by default) — use it to add `fontFeatures: [FontFeature.tabularFigures()]` on currency/amount fields so digits don't jiggle while typing. Also exports `MpFieldIcon(icon)` — the navy-at-55% leading mark used as a field's `prefix:` on the auth screens; never gold (a field ornament is not money or an action).                                                                                                                                                                                                                                                                                                                         |
| `core/widgets/pet_avatar.dart`           | Shared pet photo / avatar widget                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `core/widgets/scale_button.dart`         | Press-scale tap wrapper (0.97 scale, easeOutBack spring) — the app's standard tap feedback for custom tappable cards. Use instead of a bare `GestureDetector`.                                                                                                                                                                                                                                                                                                                                                                             |
| `core/widgets/paw_coin.dart`             | `PawCoin(size)` — the PawPoints brand mark (gold coin + dark paw, matching the marketing "paw coin"). Use it wherever PawPoints needs an icon; NEVER a star (stars are reserved for featured/bonus meanings, e.g. the Founding Member badge). Token-only, no image asset; if a real coin graphic arrives, swap this widget's internals.                                                                                                                                                                                                    |
| `core/widgets/paw_points_strip.dart`     | The navy PawPoints balance chip (icon + points + "History & Rewards") — shared by the Home tab strip and the Benefits hub so they can't drift in size/copy again.                                                                                                                                                                                                                                                                                                                                                                          |
| `core/widgets/wallet_category_card.dart` | `WalletPetCard` — ONE Benefit Wallet card per pet showing TWO stacked pool meters via `_WalletPoolMeter` (Preventive Wellness + Emergency; wallet model revised 2026-07-16 to two pools per plan — see Reimbursements below). Emergency meter only renders when `emergencyWalletCentavos > 0`. Each meter: remaining balance, progress bar, optional used/pending stats via `showStats`. Used only by the Benefits hub. Remaining-amount uses gold/goldDark (contrast-safe per mode) — it's the member's money, so it gets the accent per "Gold Marks What Matters."                                          |
| `core/widgets/staggered_reveal.dart`     | `StaggeredReveal(index, child)` — fade+slide-up entrance for list items on first load (60ms/item delay, respects `disableAnimations`). Used by the Benefits hub's wallet cards and the Reimbursements My Claims list. Reuse this for any new list reveal instead of writing another private stagger widget.                                                                                                                                                                                                                                |
| `core/widgets/agreement_checkbox.dart`   | The "I have read and accept the Membership Agreement, Privacy Policy, and Member Manual" clickwrap row (links open via `url_launcher`). Required-checked before ANY payment: Add-a-Pet plan step and the `_PlanConfirmSheet` in `plan_selection_screen.dart`. The version-stamped legal acceptance is recorded at registration (`register_screen.dart`, `_agreementVersion` must match backend `CURRENT_AGREEMENT_VERSION`) — this widget is the pre-payment reaffirmation. Keep its document list in sync with the registration checkbox. |
| `core/widgets/mp_paw_backdrop.dart`      | `MpPawBackdrop` — the cream form field of the auth screens: paints the paw-track trail behind its child and applies the bottom safe-area inset. Also exports `MpCentredScroll(padding:, child:)`, a scroll view that centres its child while the child fits the viewport and behaves like a plain `SingleChildScrollView` once it doesn't. Use both together on any new full-bleed auth-style screen instead of re-deriving the layout.
| `features/auth/`                         | Login + Register screens + `AuthBloc`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| `features/member/screens/delete_account_screen.dart` | Member-initiated account closure — App Store Guideline 5.1.1(v). A screen, not a dialog: four consequence lines plus a password field is a cramped scroll in an `AlertDialog`, on the one irreversible action in the app. Reached from the Account tab under Sign out. Anonymisation rules live SERVER-side in `backend/app/domain/account_deletion.py`. |
| `features/member/`                       | Member dashboard + Pet profile screens + `MemberBloc`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| `features/admin/`                        | QR Scanner + Deploy service screens + `AdminBloc`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |

---

## Key Business Logic

- **Pet as Hero:** Member UI MUST center the pet (name, photo, breed, sessions). Owner info is secondary.
- **QR ID:** Members display their `qr_token` as a QR code using `qr_flutter`. The token is fetched from the backend — NEVER generated client-side.
- **Service Sessions:** `remaining_sessions` comes from the backend. The mobile app reads and displays it only — NEVER mutates it directly. Only the Admin "Deploy Service" flow triggers a backend decrement.
- **Plan payments (PayMongo) — money path, treat as critical:** A plan is granted server-side via FOUR independent paths, all in `backend/app/routers/payments.py`: (1) webhook — **dead on the dev/staging env** (PayMongo delivers to one URL); (2) client poll `GET /payments/{id}` — reconciles with PayMongo server-side on every call; (3) the browser return page `/payments/return/success?payment_id=…` — reconciles + deep-links `metropaws://payment/...` back to the app; (4) profile-load safety net — `GET /members/me` reconciles the member's recent (≤7 days, ≤5) pending payments, so simply reopening the dashboard self-heals a paid-but-stuck plan (added 2026-07-07 after an Add-a-Pet checkout was PAID on PayMongo but sat `pending`). On mobile, BOTH checkout flows MUST keep the `paymentId` from `createCheckout` and poll: `PlanSelectionScreen` polls via `MemberBloc` (`PaymentStatusPolled`); `AddPetScreen` polls directly via `ApiService.getPayment` (3s timer started when "Complete Payment" is tapped, plus an `AppLinks` listener for the return deep-link; timer + subscription cancelled in dispose). NEVER discard the payment id after `createCheckout` — that regression is exactly what stranded a paid member. Both flows also gate payment behind `AgreementCheckbox`.
- **Pack Discount (2026-07-27):** 15% off the 2nd/3rd pet's plan when it's strictly cheaper than the member's best active plan — computed SERVER-SIDE only (`backend/app/domain/pricing_utils.py`). The app NEVER derives a price: plan screens display quotes from `GET /payments/quotes` (`PlanQuote` model, `ApiService.fetchPlanQuotes({petId})`; `petId` = pet being (re)activated so it's excluded from the anchor set, null in Add-a-Pet). `PlansLoadRequested(petId:)` → `PlansLoaded.quotes` (Map by planId) feeds `plan_selection_screen.dart`; `add_pet_screen.dart` fetches quotes directly alongside its plans. Quote fetch failure MUST degrade to full-price display (never block the screen) — the backend still applies the discount at checkout, so the charge is never wrong. Both `_PlanCard`s + the confirm sheet show strikethrough full price / final price / save badge; badge text uses gold (dark mode) vs goldDark (light) for contrast.
- **Plan upgrade/renewal (2026-07-28):** Rules live SERVER-SIDE in `backend/app/domain/plan_term_utils.py` — mid-term only a strictly higher plan while benefits are untouched; same/lower plans wait for the renewal window (last 30d) or expiry; every grant REPLACES benefits and restarts the 365-day year. The app only displays state: `PlanQuote` now carries `eligible`/`eligibility` (`new|upgrade|renewal|current_plan|lower_plan|benefits_used`)/`isCurrent` (tolerant defaults for old backends), and `plan_selection_screen.dart` renders a current-plan header ("active until" = `planActivatedAt + 365d`, display-only), a "Current plan" badge (outranks "Popular"), state-aware CTAs (Upgrade/Renew/Switch), and a pre-payment "benefits will be replaced" note on the confirm sheet. **Ineligible plans are HIDDEN, not shown disabled** (client decision 2026-07-29): `_PlansBody._visiblePlans` keeps only `eligible || isCurrent` cards (a null quote — fetch failure — fails open), so same/lower plans and usage-blocked upgrades disappear; when anything was hidden because benefits were already used, one explanatory line renders above the list instead. `_PlanCard` therefore never sees `lower_plan`/`benefits_used`. Entry point for pets WITH plans: `_PlanActionLink` on the Home pet card (under the QR CTA) — "Upgrade plan" / "Renew now" (last 30d) / "Plan expired — Renew", all via the same `_openPlanSelection`. Expired plans: `WalletPet.planStatus`/`planExpiresAt` (from `/members/me/wallet`) gate the Reimbursements Submit tab (inline banner + disabled button — the server 400s anyway) and tag the Benefits hub `WalletPetCard` ("Expired — renew"). Ineligible purchases attempted anyway (stale/old app) get a 409 whose `detail` surfaces verbatim via the existing CheckoutFailed snackbar.
- **Monthly memberships (2026-08-17, backend live on dev):** A plan can be paid **annually or in monthly instalments** (Agreement Rev. 5A §5.2–§5.10). Backend design is in `context/features/monthly-subscriptions.md` — read it before touching this. Mobile side: `PlanSelectionScreen` shows a `_CadenceToggle` (annual/monthly) **only when a visible plan has `Plan.priceMonthly`**; the choice is screen-level presentation state (`_cadence`, like `_selectedPlan`) and rides to the server as `CheckoutRequested(cadence:)` → `ApiService.createCheckout(..., cadence:)`. **The Pack Discount is annual-only** — it is 15% off a YEAR, so every discount affordance (strike-through, badge, savings line) is suppressed when monthly, on both the card and the confirm sheet. The sheet must always quote the figure the server is about to charge; do not let it fall back to the annual quote. **A monthly member is not immediately covered** — the first instalment buys app access only, and benefits vest after N consecutive payments (6/8/10 planned, 3/3/4 emergency, per plan). Say that before payment, not after. Continuing payments go through `InstallmentRequested(petId)` → `ApiService.payInstallment` → `POST /payments/installment`, which **reuses the existing Checkout* states** so the launch-and-poll handling is unchanged — never discard the returned `paymentId` (same money-path rule as `createCheckout`). `WalletPet` carries `membershipStatus` / `membershipStatusLabel` (§5.7 — render the server's label verbatim, never hardcode the wording) plus `subscriptionNextDueOn` / `subscriptionPaymentsMade`; `isMonthly` keys off the payment count because the wallet only lists pets that already hold a plan. **Nothing bills automatically** — there is no scheduler behind the API and no saved card while QR Ph is the only live method, so the member paying from the app is the mechanism, not a fallback.
- **Pet health records (2026-08-17):** `HEALTH RECORDS` on `pet_profile_screen.dart` holds the **vaccination card** and **care notes**. Both are member-editable; **no admin or clinic upload path exists**, by decision (Mario, 2026-08-17: "only user can upload this for now") — so never write copy telling a member to ask their clinic or support to do it. That exact string was the bug: the empty state said "Contact your clinic to upload your vaccination record" while clinics have no upload capability and the member had no route at all, because `_VaxSection` was a `StatelessWidget` that only ever *viewed*. It is now stateful and mirrors `_PhotoCompletionSection` deliberately — same re-entrancy guard, same `ApiService.maxUploadBytes` check, same `picked.name` extension trick (never `.path`, which is a blob URL on web), same `onPetUpdated` hand-back. Reuse that pattern for any third upload rather than inventing a variant. `ApiService.uploadVaxCard` now returns the refreshed `Pet` — it returned `void` for months, which is precisely why it sat with zero callers: a caller had nothing to hand back, so the screen could never show what it had just uploaded. The existing-card tile carries a quiet **Replace card** action, because a card goes stale at the next round of shots and without it the member hits the same dead end one upload later. **Care notes moved out of `PET DETAILS`** into this section: they are health information, they were hidden entirely when empty (so nothing revealed the field existed), and editing routes to the existing `PetFormScreen` rather than adding a second editor for one field. Images only, matching registration — the backend also accepts PDF, but two pickers for one task is worse than the missing format. **The larger gap is unchanged:** Manual §5 promises a vaccination *record* (vaccine name, date given, next due, history, reminders) and the model still holds a single `vax_card_url` image — that needs a `PetRecord` table, see `context/features/document-system-alignment.md` item 7.
- **Account deletion (2026-09-07) — required, and it ANONYMISES:** `DELETE /members/me` (body `{password}`) closes the caller's own account. Store policy demands it: App Store Guideline 5.1.1(v) and Google Play's data-deletion policy both require in-app, member-initiated deletion, and deactivation does not count — the app had no path at all, only an admin-side delete. Mobile: `delete_account_screen.dart` → `AccountDeletionRequested(password)` → `AccountDeleting` / `AccountDeleteSuccess` / `AccountDeleteFailure` on `MemberBloc` (no new BLoC). **The screen does not log anyone out** — it pops `true` and the Account tab dispatches `AuthLogoutRequested`, because `AuthBloc` owns the session. The password is re-checked SERVER-side (403 on mismatch): the token lives 7 days in the device keychain, so a bearer token alone would let anyone holding an unlocked phone end the membership. **The server anonymises, it does not `DELETE FROM`** — rules and reasoning in `backend/app/domain/account_deletion.py`, shaped by the published Privacy Policy §5 ("delete or anonymize … within ninety (90) days, unless required by law to retain"). Personal identifiers, pet names/notes/media (files included), notifications, reset tokens and the PawPoints ledger go; payments, subscriptions, claims and service logs stay, stripped of who the person was, because they are financial records and because every one of those tables has a non-nullable FK to `members.id` (and `reimbursements` to `pets.id`) — a real delete would either fail or take the money trail with it. The login email is REWRITTEN to `deleted+<user_id>@deleted.metropaws.invalid` rather than just deactivated: `users.email` is unique, so leaving it would permanently bar the person from signing up again with their own address. **Deliberately not gated on an active plan or a pending payment** — Apple requires deletion to be available, not conditional, and Agreement §21 says termination does not clear prior obligations; the forfeit is stated before the member confirms instead. Copy must keep saying deletion is not a refund request. **The uploaded FILES are deleted too, not just their URLs (fixed 2026-09-12).** `storage.delete_upload()` removes the object from the Supabase bucket (or local disk) before the column is nulled, so the screen's line "Your pet profiles, photos and vaccination cards are removed" is now true. Two traps this exposed: a pet has **NINE** url columns, not two — the eight identity-photo slots plus the vax card, and only two were being cleared, so `photo_with_owner_url` (a photo of the MEMBER) survived; and Supabase serves public URLs through a CDN, so a deleted object can still answer 200 for a while — check the authenticated object API, not the public URL, when verifying.
- **Role-Based Routing:** After login, MUST route by role: `member` → `MemberDashboard`, `admin` → `AdminScanner`. NEVER expose member screens to admins or vice versa.
- **Token Storage:** JWT MUST be stored in `flutter_secure_storage` under the consistent key defined in `auth_storage.dart`. NEVER store tokens in `SharedPreferences`.
- **In-app notifications:** The dashboard AppBar bell is real — badge shows the unread count (polled every 60s via `NotificationsCountRequested` while the shell is alive; `Timer` cancelled in dispose) and opens `features/member    /screens/notifications_screen.dart`. Notifications are created by the **backend** (`reimbursement_utils.notify_status`) alongside status emails — the app only reads/marks-read (`/members/me/notifications*`). Tapping a `reimbursement`-type notification marks it read and opens `ReimbursementScreen(initialTab: 0)` (My Claims). No push (FCM) yet — polling only, so nothing fires while the app is closed; email covers that.
- **Reimbursements:** Members claim money back for services paid out-of-pocket via `features/member/screens/reimbursement_screen.dart` (**2 tabs: My Claims / Submit**; accepts `initialTab`, `0` = My Claims, `1` = Submit), reached from the **Benefits** bottom tab (`features/member/screens/benefits_screen.dart`, `BenefitsTab`) — a hub that also surfaces PawPoints and the Benefit Wallet. The Wallet view lives ONLY on the Benefits hub now — `reimbursement_screen.dart` dropped its own Wallet tab because it duplicated the hub one tap away (confirmed redundant in testing); don't re-add a third tab there without removing the hub's wallet section first, or they'll drift again. Bottom nav slot 2 is FLAG-DRIVEN (see "Booking on standby" below): Home · Book/Events · Benefits · Account (`_MpNavBar._tabs` getter + the shell `IndexedStack` must stay in the same order). PawPoints also still has its Home strip shortcut. It reuses `MemberBloc` (no new BLoC) — events `ReimbursementsLoadRequested` / `ReimbursementSubmitted` / `ReimbursementResubmitted`. **All money is integer centavos** (`pesoFromCentavos()` in `core/models/reimbursement.dart` formats for display) — never send/parse whole pesos. Receipts upload via multipart field `receipt` (filename `receipt.<ext>`). `file_picker` was added for PDF receipts; `image_picker` still handles photos. Claim cards show a "View receipt" link (image viewer dialog / external PDF open via `url_launcher`). A `needs_info` claim's "Fix and resubmit" opens a **full-edit bottom sheet** (amount/provider/date/notes + optional new receipt) — the backend resubmit endpoint accepts all of these, so never reduce it back to photo-only. Amount inputs must parse comma-formatted pesos (`_parseAmount` strips separators) — plain `double.tryParse` rejects "1,500.00". **Wallet model (client decision 2026-07-16, REVISED — reverses the never-deployed single-pool design): TWO pools per plan** — `Plan.reimbursement_wallet_centavos` (Preventive Wellness) + `Plan.emergency_wallet_centavos` (Emergency) on the backend. A claim's service **category name** picks the pool: `"Emergency"` → emergency pool, everything else → preventive (name-matched in `backend/app/domain/reimbursement_utils.py` `is_emergency_category`, same pattern as the grooming cooldown; no `is_emergency` DB flag). Per-category caps (`PlanService.reimbursement_cap_centavos`) are still LEGACY and gate nothing. `GET /members/me/wallet` returns `{pets: [...], service_types: [...]}` where each `WalletPet` carries BOTH pools' `{wallet,pending,used,remaining}_centavos` and `emergency_{wallet,pending,used,remaining}_centavos` (see `core/models/reimbursement.dart`). The Submit form's category dropdown lists ALL service types; picking the "Emergency" category switches the shown balance + validation to the emergency pool, otherwise the preventive pool — blocks amounts above the active pool ("Insufficient <pool> balance") and disables Submit when that pool is used up. The backend enforces the same on submit/resubmit/approve. **Deploy note:** the dev backend ran the OLD per-category `WalletOut{categories}` model until this change; `schemas.WalletPetOut` had to be defined (the single-pool commit left it undefined → `/wallet` would 500). **Grooming rule:** a grooming-category claim is limited to once per 90 days per pet, service-date based, enforced server-side in `backend/app/routers/reimbursements.py` (`REIMBURSEMENT_GROOMING_COOLDOWN_DAYS`, matches category names "grooming"/"full grooming") — the 409 detail surfaces via `ReimbursementSubmitFailure`. Shared UI: `core/widgets/paw_points_strip.dart`, `wallet_category_card.dart` (exports `WalletPetCard`; Benefits hub only), `scale_button.dart`. **Home pet card wallet summary (2026-07-13, extended 2026-07-16 to two pools, redesigned 2026-08-20):** since booking/sessions are on standby, the Home tab's tier-skinned pet card (`_DigitalIdCard` in `member_dashboard_screen.dart`) shows per-pet wallet summaries via **`_WalletMeter`** (replaced `_WalletSummaryRow`). Pool-agnostic: takes `label` + `total`/`remaining` centavos + the `TierStyle` + a `primary` flag. **`primary` is the hierarchy** — the first pool a plan funds gets a `headlineSmall` ExtraBold balance in the tier accent with "left of ₱Y" beside it (dropping to its own line under `context.isTight`); the other pool gets one compact row with an ink figure and a 5px bar. Both pools at 12sp was the old state, and it left the card with no level between its heading and its content. **Rank the two pools with SIZE and LAYOUT only — never with opacity.** A dimmed 50% fill on the secondary bar shipped briefly and was reported from a real device as "looks already used": muted already means *not spendable* on this card (depleted or unvested), so dimming a healthy pool to say "less important" said "you cannot spend this" instead, one visual carrying two meanings. It was also measurably broken — the dimmed fill was **2.03:1 against its own track** on the De Luxe card, under the 3:1 UI floor, so a FULL bar looked the same as an empty one. Meter fills are always full-strength `tier.primaryText` (5.05:1 De Luxe, 9.4:1 Premium, 13.2:1 Standard). An **unvested** monthly pool prints no figure at all — just "Not available yet · ₱X vesting" — because a display-size number captioned "not available" lets the number win. Both meters share **`_MeterBar`** with the standby `_SessionProgressRow`, so the wallet and session visuals cannot drift again; a depleted pool tints its track with `tier.warning` at **0.35** so "spent" and "still loading" don't look identical (0.22 was too faint — the depleted and normal tracks sit only 1.10–1.14:1 apart in luminance on the dark tiers and separate almost entirely by hue, so the tint needs weight to register). Depletion is never carried by that tint alone: the figure also reads ₱0.00 and drops to `mutedText`, and the fill goes to zero width. `_HomeTab` dispatches `ReimbursementsLoadRequested()` on `MemberLoaded` (alongside PawPoints/bookings) to source this — no new BLoC/endpoint. `_SessionProgressRow` was NOT deleted; the legacy session rows still render below the wallet block, gated on `bookingEnabled`, and reappear automatically when the flag flips back on. **The "BENEFIT WALLET" / "SESSIONS AVAILABLE" headings only render when BOTH blocks are present** (`needsHeadings`) — telling two blocks apart was the only job they did, and with booking off the single heading was ~24px of pure noise above a peso figure. **Known divergence to fix:** this card's bar fills with what is LEFT (a fuel gauge, agreeing with the "₱X left" header), while `wallet_category_card.dart`'s `_WalletPoolMeter` on the Benefits hub fills with what is USED — the same visual meaning the opposite thing, one tap apart. The Home card's reading is the correct one; the hub is the one to change.
- **Direct-to-provider payments (2026-07-21, client decision — alternative to a rejected "cash advance to member" idea):** For SCHEDULED, non-emergency claims only (grooming, vaccination, check-up — never Emergency), a member can choose to have MetroPaws pay the clinic/groomer **directly** instead of reimbursing themselves, so they never front cash. This is a pre-authorization request filed BEFORE/AT the appointment, not an after-the-fact reimbursement — v1 stays fully manual on the money-out side (admin wires the provider, same as today's member payouts), no PayMongo disbursement integration. Gated behind `direct_provider_payment_enabled` in `app_settings` (same key/upsert pattern as `booking_enabled`, default OFF, exposed via `GET /settings/mobile-config` alongside `booking_enabled` — `ApiService.fetchMobileConfig()` returns both as a record, `MemberBloc._directProviderPaymentEnabled` caches the last value so screens pushed after the shell's initial fetch can read it synchronously via the `directProviderPaymentEnabled` getter). **New entity `ReimbursementProvider`** (`reimbursement_providers` table, `backend/app/models.py`) — deliberately NOT `ClinicPartner`: no linked login/User, just identity + payout fields (payout_method/account_name/account_number/bank_name mirroring `Member`'s own payout fields), admin-managed on the website's new **Providers** page (`/admin/providers`, full CRUD + active-toggle; `DELETE` blocked once a provider has any claims — deactivate instead). `Reimbursement` gained `payout_target` (`member` default | `provider`) + nullable `provider_id` FK — `provider_name` (free text) is UNCHANGED and still always populated; for provider-target claims the backend derives it server-side from the selected provider, ignoring client text. Eligibility: `reimbursement_utils.is_direct_pay_eligible_category()` = `not is_emergency_category()`. Service-date validation flips direction for this path (`_validate_service_date(..., allow_future=True)` in `backend/app/routers/reimbursements.py`) — today up to `REIMBURSEMENT_PROVIDER_MAX_FUTURE_DAYS` (default 60) ahead, vs. the member-target path's past/today-only rule — mobile's `_DateField` picker mirrors this range and MUST stay in sync with the backend env var if it changes. The member's own payout-method gate (`hasPayoutMethod`) is SKIPPED for provider-target claims — they're never the payee. Mobile: `reimbursement_screen.dart`'s Submit tab shows a "Reimburse me" / "Pay the provider directly" chooser only when the flag is on AND the picked category is non-emergency; picking "provider" swaps the free-text provider field for a picker sourced from `GET /members/reimbursement-providers` (brief/unauthenticated, active-only, never exposes payout details — `core/models/reimbursement_provider.dart`), relabels the Proof step ("quote/estimate/booking confirmation" not a paid receipt), and relaxes the date range. Resubmit does NOT allow changing payout_target/provider (matches the existing pet/category-not-editable-on-resubmit scope) — a wrong-target claim must be rejected and refiled. Website `reimbursements-table.tsx` branches its payout-destination display on `payout_target` (provider's on-file info vs. member's) via a shared `formatPayout()` helper, plus a small "Pay provider directly" row badge.
- **Booking on standby / Events tab (2026-07-09, client decision):** There are no partner clinics yet, so the Book tab is HIDDEN behind a backend feature flag and replaced by the **Events** tab (`features/member/screens/events_screen.dart`, `EventsTab`) — club events + member promos from `GET /promos` (admin-managed on the website at `/admin/promos`; new `promos` table, auto-created). The flag is `booking_enabled` in `app_settings` (`GET /settings/mobile-config`, admin toggle on the website Settings page) — the shell (`_MemberShellState`) fetches it via `MobileConfigRequested` → `MobileConfigLoaded`; default/fetch-failure state is `false` (booking hidden = safe state), and flipping the DB row restores Book on next app open WITHOUT a Play Store release. Slot 2 of both `_MpNavBar._tabs` (now a getter, not a const) and the shell `IndexedStack` swap together — never change one without the other. The Home "Next visit" section and its `BookingsLoadRequested` fetch are gated on the same flag (they deep-link to tab index 1). Do NOT delete any booking code — it's standby, not dead: when partner clinics sign, flip the flag; the grooming 90-day return rule (anti look-alike-pet fraud) must be enforced when booking returns. Events UI: `Promo` model (`core/models/promo.dart`), `PromosLoadRequested` → `PromosLoading/Loaded/Failure` on `MemberBloc`, event times entered as Manila wall-clock on the admin form (stamped `+08:00` server-side) and shown via `.toLocal()`.
- **Member profile photo:** The Account tab avatar (`_AccountView` in `member_dashboard_screen.dart`) is tappable via `ScaleButton` and uploads through `image_picker` → `ApiService.uploadMyPhoto()` → `POST /members/me/photo` (multipart field `photo`), mirroring the pet-photo upload pattern. Falls back to initials (navy/gold circle) when `member.photoUrl` is null. BLoC events/states: `ProfilePhotoUpdateRequested` → `ProfilePhotoSaving` / `ProfilePhotoSaveSuccess(member)` / `ProfilePhotoSaveFailure` (same shape as the payout-details save flow). Requires the backend `members.photo_url` column — added in `backend/migrate.py`; **must be run against each deployed DB** (dev + prod) since Render's `create_all` never adds columns to existing tables (see `backend/CLAUDE.md`). This was previously unimplemented — the Account screen used to be initials-only with no upload path at all, consistent with "Pet as Hero," until a member asked for it.

---

## BLoC Conventions

- Events MUST be past-tense actions: `LoginSubmitted`, `PetLoaded`, `ServiceDeployed`
- States MUST be descriptive: `AuthInitial`, `AuthLoading`, `AuthSuccess`, `AuthFailure`
- Each BLoC file MUST export only its own events and states — no cross-feature BLoC dependencies
- MUST use `BlocProvider` at the route level, not the widget tree root (unless state is shared across routes)
- MUST use `BlocBuilder` for rebuilds, `BlocListener` for side effects (navigation, snackbars)

---

## API Conventions

- MUST route all API calls through `core/services/api_service.dart` — NEVER call `http` directly from a BLoC or widget
- `ApiService` injects the Bearer token automatically from `AuthStorage` — NEVER attach tokens manually
- MUST parse the `detail` field from FastAPI error responses and surface it via `AuthFailure(message)` or equivalent failure state
- Base URL MUST be configured in `core/constants/api_constants.dart` only — change it there and nowhere else

---

## Design & UI Guardrails

> All design decisions — tokens, principles, responsive strategy, brand personality, and override rules — are documented in [`mobile/.impeccable.md`](.impeccable.md) (this directory). MUST read that file before generating any UI. Never use `website/.impeccable.md` or the root `.impeccable.md` as the design reference for this project.

- **LIGHT MODE ONLY (client decision, 2026-08-17).** `main.dart` pins `themeMode: ThemeMode.light` regardless of the device setting or any saved preference, and the Appearance picker is gone from the Account tab. Do NOT design or test dark variants for new work, and do NOT reinstate the picker without asking. `buildDarkTheme()` and `ThemeCubit` remain wired but unreached — dark mode is finished work that may return, and deleting it would mean rebuilding every dark-surface decision. Restoring is two edits: return `themeMode` to the `MaterialApp` and put the picker back. Existing `brightness == Brightness.dark` branches in widgets are harmless dead paths; leave them.
- **The app chrome is NAVY; the content field is cream (2026-08-17).** `appBarTheme` is navy app-wide, the Home tab opens with a navy header block (greeting + name + Founding badge + PawPoints, rounded foot at 28), and `_MpNavBar`'s capsule is navy. That trio is the 30% band of a 60/30/10 split — before it, navy appeared once on the Home screen and gold was doing navy's structural work (~10 gold marks on one screen). Six screens were ALREADY overriding the app bar to navy by hand (notifications, paw_points, reimbursement, payout_details, pet_profile, deploy_service); the theme now matches what the app was already doing, and those local overrides are harmless duplicates.
  - **`gold` on `navy` is 4.60:1, NOT 2.9:1 — this file said 2.9 for months and it was wrong** (measured 2026-08-20 with the standard WCAG 2.1 relative-luminance formula, validated against published reference pairs). Gold on navy clears AA for normal text. Keeping gold off navy is now a HIERARCHY rule rather than a contrast one: gold belongs to the Premium tier card, so on any navy surface use `AppColors.white` for emphasis, `AppColors.onNavyMuted` (4.6:1) for muted labels, and a SOLID gold fill with `AppColors.text` on top (6.1:1) when something must be gold. The active nav tab and the Claim circle's cream ring stay as they are — those choices are still right, just for the hierarchy reason, not the contrast one.
  - **`gold` on WHITE is 2.72:1 and on `surface` is 2.54:1 — those are the real failures.** Small gold text on a light card must be `AppColors.goldDark` (6.0:1 on white). Every tier now ships its own contrast-safe `accent`, so nothing derives this per-surface by hand any more (see the tier system below).
  - **The bundled Montserrat subsets do NOT contain `₱` (U+20B1).** All five files in `assets/fonts/` carry 232 codepoints and the peso sign is not among them, so every peso figure in the app renders that one glyph through the platform fallback (Roboto on Android) beside Montserrat digits. It has shipped that way and reads acceptably at 12–16sp, but it is more visible now that the Home card's balance is 20sp ExtraBold. Fixing it means re-subsetting the five TTFs to include the Currency Symbols block (U+20A0–U+20BF) — ask before regenerating font binaries. Note that a golden test shows this as tofu rather than a fallback glyph, because `flutter test` has no platform fallback chain; do not read that as the on-device result.
  - **Do NOT set `systemOverlayStyle` in `appBarTheme`.** Flutter derives the status-bar style per AppBar from its own background brightness, which is correct for both the navy bars and the one screen that paints its own light bar (`subscription_screen`). Pinning it breaks those. AppBar-less screens keep whatever the last screen set: the auth screens open on a full-bleed photo (light icons are right), and `payment_result_screen` carries an explicit `AnnotatedRegion` because its top is cream.
  - **Gold is the 10% and is now spent deliberately:** the PawPoints coin, the Founding badge, and the nav Claim circle — plus, on the pet card, only what the Premium tier skin claims. Progress-bar fills, section eyebrows, pagination dots, the greeting paw, and (as of 2026-08-20) the pet-card verified tick are ink/navy — they were spending the accent on structure. Don't reintroduce gold for anything that isn't money or an action.
- **THE TIER SYSTEM IS MATERIAL-BASED — three cards, three materials (2026-08-20).** `TierStyle` in `theme.dart` is the single source for every colour a tier-skinned surface paints with: `cardSurface` + `cardSurfaceEnd` (use `tier.surfaceGradient`), `primaryText`, `mutedText`, `accent`, `borderColor`, `dividerColor`, `meterTrack`, `warning`, `ctaFill`/`ctaLabel`, `badgeBg`/`badgeText`/`badgeBorder`, `shadow`, and `rank` (1–3).
  - The ramp is **Standard = linen (white → warm wash, matte `goldDark` accent) → De Luxe = brushed brand navy (pale-steel ink, pure-white accent, pale-steel CTA) → Premium = obsidian (near-black navy-tinted, gold ink, gold-foil CTA)**. It matches the physical kit and the light-card → metal-card → black-card convention members already read off their own wallet.
  - **What was wrong before:** De Luxe and Premium shared one surface (`0xFF111219`) and differed only in ink hue, so the two top tiers measured **1.00:1** apart — indistinguishable in the Home carousel, in direct breach of PRODUCT.md principle 4. The prestige order was also inverted: Premium (₱9,999, top tier per `backend/scripts/seed.py`) wore cool silver while De Luxe (₱5,999) got the brand gold. And the white Standard card had no shadow at all against the `0xFFF8F7F4` scaffold — 1.07:1 of separation, i.e. none.
  - **Never derive tier colours inline again.** `_DigitalIdCard` and `_DigitalPawprintSheet` each carried the same four `isLightStandard ? … : …` ternaries, which is exactly how the card and the sheet drifted; both now read `tier.*`. Muted ink is a real colour, never `white.withValues(alpha: 0.55)` — an alpha ink over a gradient changes contrast down the card.
  - **`AppColors.error` is unusable on the De Luxe card (2.6:1).** Use `tier.warning` for every alarm state on a tier surface.
  - **Accent discipline: at most TWO accent elements per card**, and on the pet card the `accent` is the *headline balance figure alone*. The secondary pool's figure, the meter fills, the verified tick, and "File a claim" all take `primaryText`. The CTA fill is the tier's own (`ctaFill`), which is what makes gold exclusive to Premium.
  - Every pair is measured against **both** gradient ends — checking only the lit top passes pairs that fail at the foot of the card. Ratios are in the comments beside each token; keep them updated if you change a value.
  - **The card's emboss is `_CardWatermark`: ONE general paw print, tilted right (`_pawTilt` 0.34rad) and riding the top-right edge — `_pawSize` 132 at `_pawInset` -14 — at 6% ink.** `_PawEmbossPainter` draws the full print — heart-shaped metacarpal pad plus four splayed toes — and simply omits the NAILS. Follows the unit-space idiom `_PawTrailPainter` (`mp_paw_backdrop.dart`) set.
    - **`_pawSize` and `_pawInset` move TOGETHER, and both were settled by stepping through renders rather than guessed.** The inset is a fixed pixel bite; the size decides how much of the print that is. At 132/-14 the outer tips are trimmed and the pad plus the whole toe arc survive. Geometries that measurably stopped reading as a paw: 220px at -46 (pad + two toe fragments) and 140px at -58 (bare pad — a lopsided teardrop, which shipped briefly before being caught on a real device). Shrink the size without easing the inset and a toe goes.
    - **"General" means clawless, NOT plainer.** A version that replaced the heart pad with a plain oval was rejected: dropping the pad shape along with the claws threw away what makes a print read as a paw pad. Remove the nails; keep the drawing.
    - **Do NOT make it species-specific** (client decision, 2026-08-20). A dog-paw/cat-paw split was built and rejected — it is a brand texture, not a species read-out, and the breed line two rows away already says "Dog" or "Cat" in words. (If it ever returns: Material ships exactly ONE paw glyph across all 8,825 codepoints, so dog-vs-cat can only come from a painter, and the tell that survives 6% alpha is claws.)
    - **The painter fits the ROTATED path's bounds to its box** (`Path.transform` → `getBounds()` → scale). That is what lets the print sit flush in the corner without losing toes. Size the upright paw and rotate afterwards and the diagonal leaves the box, which is how every earlier attempt failed: 140px at `-58/-46` left only the bare pad — a lopsided teardrop that reads as a smudge, and it shipped briefly before being caught on a real device — and 172px at `-16/-22` cut the right-hand toe off. Crop the paw and you lose the toes that make it a paw.
    - Ink, never gold. **6% is a ceiling, not a starting point:** at 7% the tightest pair on the card (De Luxe muted ink over the stamp) drops to 4.59:1, so raising the alpha breaks AA before it looks better.
- **"Add pet" belongs to the Your pets section header, not the page footer.** It was the last element on Home, under the pagination dots, styled as the quietest thing on screen — it read as end-of-list chrome. Adding pets 2 and 3 is where the Pack Discount lives, so burying it cost conversions, not just tidiness. `_AddPetAction` is a real 44px target beside the heading.
- **The Home header carries member-level facts only.** It shows the greeting, first name, and the Founding badge. It deliberately does NOT show a plan tier: that badge used to be the HIGHEST tier across the member's pets, so someone with one Premium pet and two Standard ones read as "Premium", and a monthly subscriber three payments in — with no benefits yet — read as though they held the whole plan. Tier belongs to a pet, and the Home pet card carries its own `TierBadge` plus a plan-status line. Don't put it back.
- **The pet card states the plan (2026-08-18).** `_DigitalIdCard` shows `TierBadge` + a status line at full card width, directly under the identity block. Before this the card showed no plan at all — which made the "Upgrade plan" link at its foot an instruction to upgrade from an unnamed thing, and meant the sentence above ("every pet card already carries its own TierBadge", the stated reason for removing tier from the header) was **not true**: tier had disappeared from Home entirely. A healthy annual plan shows the **tier alone** — no expiry date (client decision, 2026-08-18); plan_selection already states the date where it matters, at the point of upgrading or renewing. The status line is reserved for the two cases that are warnings rather than dates: `Expired` (error colour), and the server's verbatim `membershipStatusLabel` for monthly members (Agreement §5.7 — never paraphrase it; they are not yet covered while vesting, and a bare tier badge would imply they were). If a date is ever reinstated, **never "Renews on"**: nothing bills automatically, there is no scheduler behind the API and no saved card, so promising a renewal is a false statement about the member's money.
- **The auth screens (login / register / forgot-password) are one surface.** `MpBrandPhotoStrip` (photo header, rounded 28 foot, brand lockup, `AnnotatedRegion` forcing LIGHT status-bar icons because these screens carry no AppBar for Flutter to derive the style from) sits over `MpPawBackdrop` + `MpCentredScroll`. Copy is warm and pet-voiced; the paw trail is INK, the CTA is NAVY, and secondary links are NAVY — `AppColors.gold` on the cream surface is only 2.7:1 and the old auth screens were failing it. Keep gold out of auth entirely: there is no money moment here.
  - **A field with a leading icon must not animate its label.** `MpTextField` sets `floatingLabelBehavior: always` whenever `prefix` is passed. Flutter indents the input text past a `prefixIcon` but floats the label to the CONTAINER edge, so the label slides up AND ~40dp left across the icon on focus, and `InputDecoration` cannot align the two positions. `never` is worse — the label is hidden the moment the field takes focus, and a filled field shows none at all. Don't add a `prefix` icon expecting the standard float.
  - **`Scaffold` hides the keyboard from its own body.** With `resizeToAvoidBottomInset` on (the default) it strips the bottom view inset from the MediaQuery it hands the body, so `MediaQuery.viewInsetsOf(context).bottom` inside any body widget reads 0 forever and a keyboard check there silently never fires. Call `MpBrandPhotoStrip.keyboardIsUp(context)` from the build method that RETURNS the Scaffold and pass the result down — that is why the header takes a `compact` flag rather than detecting it itself.
- **Date of birth is a three-column WHEEL — one field, one sheet (client decision, 2026-08-27).** `_BirthDateField` opens `_BirthWheelSheet`: Month · Day · Year in Philippine reading order, built from `ListWheelScrollView` with the app's own type and a `surfaceContainerHighest` selection band, not `CupertinoDatePicker`.
  - **Two earlier designs were built, verified on device and rejected before this one — don't cycle back through them.** (1) Three plain dropdowns: a 12-item and a 37-item list scrolled inside a cramped popup on a field too narrow to print "Birth month" in full. (2) Three typed numeric boxes, which the published research does favour for a HUMAN date of birth — but that finding is about long option lists and ambiguous single fields, and it forced a March → 3 mapping on a membership with mixed digital comfort. (3) A grid-picker sheet per part, which fixed the scrolling but meant **three separate modal trips to state one date**, with no way to see month, day and year together. The wheel is one trip and shows all three at once.
  - **The usual anti-wheel argument does not apply here.** It is aimed at HUMAN birthdays, where the year column runs to ~118 entries. A pet's runs to 37 and clusters in the last fifteen, so the spin is short.
  - **"Not sure" is the FIRST entry on the day wheel, not a checkbox beside it.** The exact day is optional — pets are adopted and rescued and owners genuinely do not know it, which is why `birth_day` is nullable — and a wheel otherwise forces a value in every column. Keeping it inside the wheel means one control in the wheel's own idiom. Do not "tidy" it into a separate toggle.
  - **`_reconcileDay` is load-bearing.** The day wheel is cut to the current month's length, and spinning the month pulls a too-large day back to that month's last day (30 August → February gives 28, verified on device). The original dropdown flow sent 31 February to the backend quite happily.
  - **Only the MONTH wheel loops.** Every column opening on its first item left the top half of the sheet blank, which reads as a rendering fault; the month is genuinely cyclic so it wraps and opens on the current month. Day and year keep their boundaries because the empty space there is meaningful — nothing precedes "Not sure", and nothing is newer than this year. A looping year would put 1990 directly after 2026. A looping wheel reports raw indices that run negative and past the end, so `_Wheel` folds them back before anyone reads one as a month.
  - The field itself passes `showLabel: false` — the group heading above it already says "Date of birth", and an `InputDecorator` label printed it a second time.
  - **Keep the age echo.** "28 February 2023 · about 3 years and 5 months old" has survived all four designs because it does a job no control can: 2013 is as valid a year as 2023, and only the age gives a mis-spin away.
  - `_PickerField` is built on `InputDecorator` so it inherits `InputDecorationTheme` exactly. It sits among real text fields and must not read as a different species of control — don't hand-roll a container for it.
- **`payment_result_screen.dart` and `subscription_screen.dart` are DEAD CODE (confirmed 2026-08-27).** Nothing imports `subscription_screen`, and `payment_result_screen` is imported only by it, so neither is reachable. The two live post-checkout surfaces are `_DoneStep` in `add_pet_screen.dart` (registration) and `_SuccessBody`/`_FailureBody` in `plan_selection_screen.dart` (an existing pet). Don't polish the dead pair, and don't copy from them — they hardcode font sizes and `Colors.redAccent`, and `PaymentResultScreen` takes a `paymentId` it never uses.
- **The pay hand-off screen states the amount (2026-08-27).** `_DoneStep`'s pending half used to read "Complete your payment to activate the plan" and name no pet, no plan and no figure — asking a member to pay without saying what for. It now carries an `_OrderSummary` (pet photo + name, plan, cadence, itemised Pack Discount, total) and the CTA reads "Pay ₱2,999 →", because nobody should tap *pay* to discover the amount in a different app.
  - **Gold is spent on the total and nothing else on that card.** The rest is ink, per the 60/30/10 rule.
  - **The Pack Discount is never itemised against a monthly instalment** — it is 15% off a YEAR. `_OrderSummary` suppresses the whole discount block when `isMonthly`.
  - **Monthly says so BEFORE the money moves** (Agreement §5.7): the pending screen carries a line that app access starts now and benefits open up as payments continue, and the success half never tells a monthly member their benefits are live.
  - The success half is the moment PRODUCT.md principle 2 marks for joyful treatment, so it shows the pet's own front-face photo (already in memory from step 2) ringed in success green, then three "what is ready now" cards. It used to promise **"session credits"** — a benefit the app no longer runs; the plan funds the **Benefit Wallet**. Check that wording against the current wallet model before changing it again.
  - The app-bar title tracks the state: "Almost there" while payment is pending, "All done!" once paid. It read "All done!" over a body that said "One step left".
- **THE EMERGENCY CATEGORY NAME MATCH MUST MIRROR THE BACKEND (bug fixed 2026-08-27).** `_kEmergencyCategoryNames` in `reimbursement_screen.dart` mirrors `EMERGENCY_CATEGORY_NAMES` in `backend/app/domain/reimbursement_utils.py` — currently `{"emergency", "emergency stabilization"}`. The app was matching `== 'emergency'` alone while the seeded category is literally **"Emergency Stabilization"**, so an emergency claim showed the *Preventive Wellness* balance, validated the amount against the wrong pool, and offered direct-to-provider pay that the server refuses for emergencies. The app only decides what the member is SHOWN — the server routes the money — so a disagreement is silent and expensive, and it was live. **Renaming a service category in the admin UI breaks this again**; the backend file says the durable fix is an admin-editable `ServiceType.is_emergency` flag, and until that exists these two lists must be edited together.
- **`errorMaxLines: 3` is set in BOTH input decoration themes (2026-08-27).** Material clips a validation message to ONE line, which turned "Insufficient Emergency Benefit balance — ₱900.00 left" into "…balance — ₱90…" and hid the figure the member needed to act on. A clipped error is worse than a long one, and this is app-wide — don't remove it to tighten a layout.
- **The Reimbursement Submit form is sectioned, with a pinned submit (2026-08-27).** Five beats: What happened (pet, category, benefit card) → How it gets paid → The visit → How much → Proof.
  - **`_BenefitCard` states the pool once**, directly under the two fields that decide it. It replaced a `bodySmall` line under the pet field PLUS three separately hand-styled banners scattered down the form, which meant the balance and the reason it couldn't be spent were never on screen together. Gold is the member's money and it stops being gold the moment the money isn't theirs to spend (expired/exhausted → error, vesting → muted).
  - **`blockedReason` is computed once** and feeds both the card and the footer, so the disabled button and the text above it can never disagree about why. The reason used to be a banner scrolled somewhere above a button at the foot of a two-screen form.
  - **The two claim paths are cards, not a dropdown** (`_PayoutChoice`). They change who receives the money, what counts as proof, and whether the date may be in the future; a menu showed none of that. The payout-method warning moved to sit beside the choice that causes it.
  - **The submit footer lives in the tab's own Column, not `Scaffold.bottomNavigationBar`** — the Scaffold slot would show it on the My Claims tab too. That also means it sits ABOVE the keyboard rather than behind it, which is right here: the last fields are text, and submitting straight after typing is the common case.
  - `_amountImpact` echoes the parsed figure and what it leaves: "₱500.00 claimed · ₱400.00 left after this". "1500", "1,500" and "1500.00" all mean the same thing to `_parseAmount`, and this is the only place that says so before the money moves.
  - `_NoticeCard` is the one inline-notice treatment; the form previously hand-rolled four with different fills, borders and radii for the same class of message.
  - "Receipt / ref. no. (optional)" is now **"Reference number (optional)"** — the old label was abbreviated to survive a 329dp screen, which clipped the one word telling a member they could skip it. Spell it out; see the label rule.
- **NEVER put `autovalidateMode` on a `Form` — put it on each field (2026-08-27).** Flutter's `Form`-level `AutovalidateMode.onUserInteraction` marks the WHOLE form as interacted with the first time ANY one field changes, then validates every field. On Add-a-Pet that meant choosing "Dog" instantly turned the name, breed and both birth dropdowns red — before the member had reached them. Verified on device. `MpTextField` takes an optional `autovalidateMode` for exactly this; set it per field and leave the `Form` alone. A bare `FormField` (the choice-tile pattern below) takes it directly.
- **Add a Pet is Details → Photos → Plan → Done (redesigned 2026-08-27, `add_pet_screen.dart`).** The old shape was Details → Health Card → Plan, where step 0 carried ten fields AND three photo tiles while step 1 held one optional upload. Photos now have their own step and the vaccination card rides along at the foot of it. The step constants (`_stepDetails`/`_stepPhotos`/`_stepPlan`/`_stepDone`) exist so the step machine reads in words.
  - **The primary CTA lives in `Scaffold.bottomNavigationBar`, not at the foot of the scroll.** `_buildFooter` returns the right action per step. The old Continue sat below two screens of form, so the way forward was invisible for the whole time the member was typing. **Scaffold puts this slot BEHIND the keyboard on purpose** — `_ScaffoldLayout` positions it at full screen height while shrinking the body by `minInsets.bottom`, so nothing overlaps and the bar simply hides while the IME is up. That is correct Android behaviour; don't "fix" it by moving the bar into the body. The footer wraps its content in `SafeArea(top: false, maintainBottomViewPadding: true)` — under Android 15/16 edge-to-edge enforcement that padding is the only thing between the button and the gesture handle, and `maintainBottomViewPadding` stops the bar changing height mid keyboard animation. Because a `bottomNavigationBar` is present, Scaffold already strips the body's bottom padding, so the body's `SafeArea` MUST pass `bottom: false` or you get a dead cream band.
  - **`PopScope(canPop: false)` routes the Android back gesture through the step machine.** Before this, back popped the entire screen from any step: three photos and ten fields in, one swipe discarded everything, unasked. `_handleBack` is now the single exit path for the app-bar arrow and the gesture alike — step back, or confirm the discard on step 0, or pop `true` when `_createdPetId != null` (the pet exists server-side after a partial failure, so the dashboard must still refresh).
  - **Two-option answers are choice tiles, not dropdowns.** Pet type and sex render both options at 52dp via `_ChoiceField`, which wraps a `FormField<String>` so a missing answer reports itself under the control. Every one of those used to be a `_snack()` fired from `_nextStep` — a message at the bottom of the screen naming a field further up, gone before the member looked. `_firstIncompleteField()` + `Scrollable.ensureVisible` carries the view to the first problem instead.
  - **A half-width dropdown cannot hold "Birth month" at 384dp** — it rendered as "Birth mon…". The group carries the noun (`Date of birth`) so each field is one whole word (`Month`, `Year`). Same reason the vaccination row dropped its "Optional" badge: it cost enough width to print "Vaccination…", and the heading above already says it. Per the spell-it-out rule, a truncated label is worse than a shorter one.
  - **Birth day is clamped to the month** (`_daysInMonth`) and only offered once month and year are set. The flow used to accept 31 February quite happily, and a future birth date was reachable too — `_birthIsFuture` blocks it and the age readout ("About 3 years and 5 months old") is what makes a mistyped year visible at all.
  - **One picker serves all four image slots** (`_Shot` enum + `_pickInto`), replacing four near-identical `_pickX` methods that each had to remember the size check. It offers the camera as well as the gallery — a member registering a pet is usually holding the pet. No media permission is involved (system photo picker), so the Play Store rule above still holds.
- **THE FLOATING NAV CLEARANCE IS DERIVED, NOT A CONSTANT (2026-09-07).**
  `navClearanceOf(context)` in `member_dashboard_screen.dart` replaced
  `const kNavClearance = 96`. The capsule is drawn OVER the page
  (`extendBody: true`), so each scrollable pads its own foot to clear it, and the
  bar's own padding ends in the system inset — which is not a fixed number: ~0 on
  an older Android, ~24 with Android gesture nav, ~48 with the 3-button bar, and
  **34 on every iPhone with a home indicator**. The old 96 was bar (62) + lift
  (18) + a guessed 16 and counted no inset at all, so the last row of the pet
  list, the claims list and the events list sat *under* the capsule by ~18pt on
  Android and ~28pt on iPhone. The scrim gradient is what made that read as
  intentional instead of as the bug it was. `_MpNavBar` now reads the same
  `_kNavBarHeight` / `_kNavBarLift` / `_kNavBarBottomGap` /
  `_kNavBarFallbackInset` constants, so the space the bar takes and the space
  left for it cannot disagree again. `test/nav_clearance_test.dart` pins all
  four insets — a const put back here fails it.
  - Call sites are `EdgeInsets`, not `const EdgeInsets`, in
    `member_dashboard_screen` (×4), `benefits_screen` and `events_screen`. Adding
    a fifth scrollable tab means adding the padding too; nothing enforces it.
- MUST use `Theme.of(context)` from `theme.dart` — NEVER hardcode colors, font sizes, or spacing
- MUST maintain 44×44px minimum touch targets on all interactive elements
- MUST wrap all forms in `SingleChildScrollView` to handle keyboard avoidance
- MUST apply `SafeArea` on all screens
- MUST use `SnackBar` for transient feedback, `AlertDialog` for confirmations
- MUST use `CircularProgressIndicator` with navy color for loading states
