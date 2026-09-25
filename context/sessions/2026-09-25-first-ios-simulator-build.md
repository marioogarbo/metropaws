# 2026-09-25 — First iOS build: it runs on the simulator

First session on a Mac (macOS 26.7, Xcode 27.0, Flutter 3.47.4, CocoaPods).
The iOS scaffolding from 2026-09-07 had never been compiled. It now builds and
runs on the **iPhone 17 simulator, iOS 27.0**, against the local backend on the
dev Supabase project. No Apple account exists yet, so nothing has run on a real
iPhone.

---

## The keeper: `mobile_scanner` v6 made the app uninstallable on the simulator

The first build succeeded and the install failed with **"MetroPaws Needs to Be
Updated"** — the binary was x86_64-only. Cause: `mobile_scanner` ^6 depends on
Google ML Kit, which ships no arm64 simulator slice, so Flutter excluded arm64
for the whole app. iOS 26+ simulators on Apple Silicon will not run an
x86_64-only app, and iOS 27 is the only runtime Xcode 27 installs.

Fix: `mobile_scanner` ^6.0.0 → **^7.4.2**. On iOS v7 uses Apple Vision instead of
ML Kit, installs via Swift Package Manager rather than CocoaPods, and the three
APIs `camera_scan_page.dart` uses are unchanged. `lipo -archs` on the built app
now reports `x86_64 arm64`. The scanner itself is **unverified** — the simulator
has no camera; it needs a real-device check once TestFlight exists.

## Other things the first build changed

- **Deployment target 13.0 → 15.5**, written by the first `pod install`.
  `Podfile`, `Podfile.lock` and the SwiftPM `Package.resolved` files are now
  committed.
- **Xcode 27 has no `Simulator.app`.** The window is
  `/Applications/Xcode.app/Contents/Applications/DeviceHub.app`.
- **`backend/run.sh`** — macOS/Linux port of `run.ps1`, same flags
  (`--env`, `--port`, `--host`, `--reload/--no-reload`) and the same `PROD`
  confirmation. `.env.dev` must be copied over from the Windows machine by hand;
  it is gitignored and the backend refuses to start without `DATABASE_URL`.

## Verified by eye on the simulator

Login, Join the club, member Home (navy header, PawPoints, pet carousel,
floating nav clear of the home indicator) and the pet profile. Status-bar icon
colours, Dynamic Island clearance and Montserrat all correct on Impeller.

Two bugs found on the pet profile and fixed in `pet_profile_screen.dart` — both
cross-platform, not iOS-specific:

1. **Pet details values sat at the row's midpoint.** `Spacer` + `Flexible` split
   the free width in half, so `textAlign: right` had nothing to align against.
   Now `Expanded`.
2. **Hero chip read "dog · Poodle"** while the dashboard card read "Dog". Species
   is stored lowercase and only the dashboard capitalised it.

**Left open:** the membership card shows "Standard [Standard]" — plan name and
TierBadge repeat the same word. Design call, not changed.

## Not yet checked

Events, Claim, Benefit and Account tabs; keyboard avoidance on Edit profile;
the iOS photo permission prompt; Delete account (open only — confirming it
anonymises the dev test account).

## Test loop (Mac)

```bash
cd backend && ./run.sh                       # local API on :8000, dev DB
cd mobile && flutter build ios --simulator --debug \
  --dart-define=ENV=dev --dart-define=API_URL=http://localhost:8000
xcrun simctl install booted build/ios/iphonesimulator/Runner.app
xcrun simctl launch booted com.metropaws.mobile
```

The simulator shares the Mac's network, so `localhost` reaches the local API
(unlike the Android emulator's `10.0.2.2`). The iOS Keychain survives reinstall,
so a rebuild stays signed in.
