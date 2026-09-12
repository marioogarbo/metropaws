# Guide 2 — Building and Publishing MetroPaws for iOS

**Who this is for:** whoever builds and ships the app — Mario, or any developer
picking this up later.

**Prerequisite:** the Apple Developer Program Organization account must already
exist. That is [Guide 1 — Apple Developer Account Setup](./APPLE_DEVELOPER_ACCOUNT_SETUP.md).
Nothing here works without it.

**Verified:** 7 September 2026, against Apple's current requirements.

---

## Two hard requirements before anything else

**1. You need a Mac.** iOS cannot be built on Windows. `flutter create` and every
file edit in this repo work on Windows, but compiling, the simulator,
`pod install`, archiving and uploading all require macOS with Xcode. There is no
workaround short of a cloud Mac or a CI service.

**2. Xcode 26 or later is mandatory.** Since **28 April 2026** App Store Connect
rejects any build not made with Xcode 26+ against the iOS 26 SDK. Xcode 26
requires **macOS Sequoia 15.6 or later**, and the newest point releases require
macOS Tahoe 26.2. Check the Mac's OS version before assuming it can build —
an older Mac that cannot run Xcode 26 cannot ship this app at all.

```bash
sw_vers                  # macOS version
xcodebuild -version      # must report Xcode 26.x or later
flutter doctor -v        # should report no iOS issues
```

---

## Where the project stands right now

Everything in this section is **already done and committed** — it is context, not
work for you.

| Item | State |
|---|---|
| `mobile/ios/` project | Created. Bundle id `com.metropaws.mobile`, iPhone-only, portrait-only, iOS 13 deployment target. |
| `Info.plist` | Complete — `metropaws` URL scheme, camera + photo-library strings, `UIUserInterfaceStyle = Light`, `ITSAppUsesNonExemptEncryption = false`. |
| App icons | Generated for iOS, alpha channel stripped. |
| Launch screen | Navy with the white logo, matched to the Flutter splash. |
| `PrivacyInfo.xcprivacy` | Written, **but not yet added to the Xcode target** — see the next section. |
| Account deletion | Built (required by Apple). **Backend must be deployed first.** |
| `Podfile.lock` | Does not exist yet — your `pod install` creates it. |
| Compiled, ever | **No.** This has never been built. Expect first-build friction. |

Full engineering detail is in `mobile/CLAUDE.md` → **iOS Platform**, and the
store-side blockers are in `context/features/ios-distribution.md`.

---

## Part A — One-time Xcode setup

Do this once, on the Mac, in order.

### A1. Install pods

```bash
cd mobile/ios
pod install                      # creates Podfile.lock
cd ..
```

If CocoaPods is missing: `sudo gem install cocoapods`. From here on **open
`ios/Runner.xcworkspace`, never `ios/Runner.xcodeproj`** — the project file alone
does not know about the pods.

### A2. Add the privacy manifest to the target

`ios/Runner/PrivacyInfo.xcprivacy` exists but Xcode does not yet copy it into the
app. Creating the file is not enough — Apple looks for it **inside the built
bundle**.

1. Open `ios/Runner.xcworkspace` in Xcode.
2. Drag `PrivacyInfo.xcprivacy` from Finder into the **Runner** group in the
   project navigator.
3. When prompted, tick **Runner** under "Add to targets", and choose
   **Create groups** (not folder references).
4. Confirm it appears under **Runner → Build Phases → Copy Bundle Resources**.

It must land at the root of the bundle (`Payload/Runner.app/PrivacyInfo.xcprivacy`).
Verify after your first archive:

```bash
unzip -l build/ios/ipa/*.ipa | grep -i privacyinfo
# expect: Payload/Runner.app/PrivacyInfo.xcprivacy
# NOT nested under Frameworks/
```

### A3. Signing

In Xcode, select the **Runner** target → **Signing & Capabilities**:

1. Tick **Automatically manage signing**.
2. Set **Team** to the MetroPaws organization.
3. Confirm **Bundle Identifier** reads `com.metropaws.mobile`.

Xcode creates the distribution certificate and provisioning profile for you.
Automatic signing is the right choice here — manual profiles are only worth the
trouble for CI, and there is no CI.

If the bundle id is not yet registered, register it first at
**<https://developer.apple.com/account/resources/identifiers>** → **+** → **App
IDs** → **App**, description `MetroPaws`, explicit bundle id
`com.metropaws.mobile`. No special capabilities are needed — the app uses no push
notifications, no sign-in-with-Apple, no associated domains.

### A4. Create the app record in App Store Connect

At **<https://appstoreconnect.apple.com>** → **Apps** → **+** → **New App**:

| Field | Value |
|---|---|
| Platform | iOS |
| Name | `MetroPaws` (must be unique across the App Store) |
| Primary language | English (U.S.) |
| Bundle ID | `com.metropaws.mobile` |
| SKU | `metropaws-ios-001` (internal only, never shown) |
| User Access | Full Access |

---

## Part B — Before every release

### B1. Deploy the backend first

The Account tab's **Delete account** row calls `DELETE /members/me`. If the
backend is not deployed, that row returns 405 and a reviewer finds a broken
button on the one feature Apple checks for.

No database migration is needed — there is no schema change. Just deploy.

### B2. Set the version

`pubspec.yaml` drives both iOS version strings: `version: 1.7.0+14` becomes
`CFBundleShortVersionString` 1.7.0 and `CFBundleVersion` 14.

- **iOS build numbers must increase with every upload**, even for a build that is
  never released. Uploading the same number twice is rejected.
- iOS and Android build numbers are tracked separately by the stores, but they
  share `pubspec.yaml` here. Simplest rule: bump the number for any upload to
  either store and never reuse one.

### B3. Check the environment define

A release build **must** target production:

```bash
flutter build ipa --release --dart-define=ENV=prod
```

`ApiConstants` defaults release builds to `prod` even if the flag is forgotten —
that safety net exists because a shipped Android build once fell back to
localhost and Google's reviewer "couldn't log in." Pass the flag anyway.

---

## Part C — Build and upload

```bash
cd mobile
flutter clean
flutter pub get
cd ios && pod install && cd ..
flutter build ipa --release --dart-define=ENV=prod
```

The IPA lands in `build/ios/ipa/`.

Then upload by whichever route you prefer:

**Transporter** (simplest) — install Apple's free Transporter from the Mac App
Store, sign in, and drag `build/ios/ipa/*.ipa` in.

**Xcode** — `open build/ios/archive/Runner.xcarchive`, then **Validate App**
(worth doing; it catches problems before the upload) followed by
**Distribute App → App Store Connect**.

Processing takes roughly 15–30 minutes, after which Apple emails you. Two
possible outcomes:

- **Build is ready** → it appears in TestFlight.
- **ITMS-9xxxx warnings** → read them carefully. The likely ones here are
  **ITMS-91053** (an undeclared required-reason API — add it to
  `PrivacyInfo.xcprivacy` and re-upload) and **ITMS-91061** (a *plugin* missing
  its own privacy manifest, which you cannot fix in our manifest — the plugin
  must be updated). `file_picker` has a known history of this; we are on 8.1.2.

> **Apple's first-upload email is the only authoritative list of required API
> declarations.** Our manifest declares `NSPrivacyAccessedAPICategoryUserDefaults`
> defensively. Reconcile it against what Apple actually reports.

---

## Part D — Test on TestFlight before submitting

Do not submit a build that has never run on a real iPhone. This app has never
been rendered by Apple's graphics engine.

**In App Store Connect → TestFlight**, add yourself as an internal tester (up to
100, no review needed), install via the TestFlight app, then walk this list:

### Things specific to this app that need eyes on glass

| Check | Why it is on this list |
|---|---|
| **Nav bar clearance** — scroll each of Home, Events, Benefit, Account to the very bottom | The clearance was recalculated for the iPhone home indicator. The last item must sit clear of the floating capsule. |
| **Launch screen → splash handoff** | The logo's vertical position was derived from the Dart layout, **not measured on a device**. If the logo visibly jumps when the app starts, adjust the `centerY` multiplier (currently `0.836`) in `LaunchScreen.storyboard`. |
| **Nav capsule shadows, tier card gradients, the paw watermark on pet cards** | iOS renders only on Impeller, and this UI has never been drawn by it. These are the primitives most likely to look different. |
| **Peso signs (₱)** | The bundled Montserrat has no `₱` glyph, so iOS substitutes SF Pro. Check the Home card's large balance figure. |
| **Turn the phone to dark mode** | `UIUserInterfaceStyle = Light` should keep the keyboard, text-selection menu and photo picker light. If any go dark, that key is not taking effect. |
| **Swipe from the left edge inside Add a Pet and the claim form** | Both use `PopScope(canPop: false)`, which disables the iOS swipe-back. Confirm the app-bar back arrow is present — it is the only way out. |
| **Pay for a plan end to end** | Confirm the browser hands back to the app via `metropaws://`. On iOS the return page's automatic redirect is often blocked, so also test tapping **Return to MetroPaws** manually. |
| **Camera and photo picker** | First use should show our permission wording from `Info.plist`. |
| **Delete account** | The whole flow, against a throwaway account. This is what Apple checks. |
| **Delete the app and reinstall** | iOS Keychain survives deletion, so you may come back signed in. Confirm a stale session recovers cleanly rather than hanging. |

---

## Part E — Complete the store listing

All in App Store Connect. Every field below is required before you can submit.

### E1. Screenshots

Required for **6.9-inch iPhone** (1320 × 2868 or 1290 × 2796). If you do not
supply 6.9", you must supply 6.5" (1284 × 2778 or 1242 × 2688) — otherwise the
submission is rejected. Up to 10 per size; 3–5 is normal.

`tools/store-art/` already generates the Play Store art and is the obvious
starting point for the iOS sizes.

### E2. Age rating

Apple replaced this questionnaire during 2026 — it now has 4+, 9+, 13+, 16+, 18+
and **new mandatory questions about social-media features**, required for new
submissions from September 2026. MetroPaws has no user-generated social feed, so
answer those "no", honestly and specifically. Do not over-declare.

### E3. App Privacy

Answer the questionnaire so it **matches `PrivacyInfo.xcprivacy` exactly**.
Mismatched privacy disclosure is the most common privacy rejection. Ours declares:

Name · Email address · Phone number · Physical address · User ID · Payment info
(payout details only — the app never touches card data) · Photos · Other user
content (pet details and care notes).

All **linked to identity**, all for **App Functionality**, **none for tracking**,
and `NSPrivacyTracking` is false.

- **Privacy Policy URL:** `https://metropaws.ph/privacy-policy`
- **Account deletion:** confirm the app supports it. It does now.

### E4. App Review Information — the part that decides this submission

Two fields matter more than the rest.

**Demo account.** Everything is behind a login, and Google already rejected this
app once over access. Put the real credentials in the sign-in fields, and check
first that the account has **at least one pet on a non-expired plan** — otherwise
the reviewer sees empty states and none of the app.

**Notes.** This is where you defuse the payment question. Reviewers routinely
misread "membership plan unlocks app features" as digital content under
guideline 3.1.1, which would mean Apple's 30% and a rebuild. It is not: under
**3.1.3**, real-world services must use external payment and may *not* use in-app
purchase. Say so plainly, and lead with the real-world service:

> MetroPaws is a pet-wellness membership club in the Philippines. A membership
> funds real-world services for the member's pet — veterinary visits, grooming,
> and cash reimbursement of money the member has already spent out of pocket at
> a clinic. It is not digital content and unlocks no digital features, so
> payment is taken outside the app in accordance with guideline 3.1.3.
>
> Membership is paid by card or e-wallet through PayMongo, our licensed
> Philippine payment provider, in the device browser. The app itself is free.
>
> Demo account: <email> / <password>. This account has an active plan and one
> registered pet, so the Home, Benefit and Reimbursement tabs are populated.
>
> The app also contains staff-only screens for clinic partners and
> administrators, reachable only with staff credentials. Members never see them.
>
> Account deletion: Account tab → Delete account.

Also fill in a contact name, phone and email that will be answered.

### E5. Remaining metadata

Description, keywords, promotional text, **Support URL** (required —
`https://metropaws.ph` or a support page), category (Lifestyle, or Medical),
copyright.

**In the description, do not write anything resembling "unlock premium
features."** That phrasing is what invites the 3.1.1 misreading.

---

## Part F — Submit

**Add for Review → Submit**. Expect **2–5 days** for a first submission (1–3 days
just "Waiting for Review", longer at peak), then usually 24–48 hours per update
after that. Roughly 40–60% of first-time submissions are rejected, so plan for at
least one round trip.

If rejected, Apple explains which guideline in Resolution Center. Reply there —
a written reply resolves misclassifications faster than resubmitting blind.

### The rejections most likely to hit this app

| Guideline | Risk | Prepared answer |
|---|---|---|
| **3.1.1 / 3.1.3** — payments | Reviewer reads the membership as digital content. | The review note in E4. Real-world services, external payment required, IAP not permitted. |
| **5.1.1(v)** — account deletion | Missing or broken deletion. | Built. Just make sure the backend is deployed. |
| **2.1** — App Completeness | The PawPoints **Rewards** tab lists rewards and prints "You have enough points!" with nothing to tap, because redemption is not built. A reviewer can read that as unfinished. | **Decide before submitting:** hide the tab behind the existing feature-flag pattern, or reword it as a progress tracker that says redemption is coming. Not yet decided — see `context/features/ios-distribution.md`. |
| **5.1.1** — login access | Reviewer cannot get in. | Demo account in the review fields, with an active plan. |
| **2.1** — crashes | First-ever Impeller render. | Part D. Do not skip TestFlight. |
| Payment cannot be completed | PayMongo's wallet is still pending approval, so a reviewer may be unable to pay at all. | Check `context/features/paymongo-payment-methods-blocker` before submitting. If payment cannot complete, say so in the notes rather than letting the reviewer discover it. |

---

## Part G — After approval

1. Release manually rather than automatically, so you choose the moment.
2. Turn on the App Store badge on the website — `website/components/app-store-buttons.tsx`
   currently renders a deliberately inert badge driven by `IOS_STATUS_LABEL`.
3. Update `context/features/ios-distribution.md` and
   `context/features/mobile-unreleased.md` — the latter is meant to be **emptied**
   when a build ships.
4. Note the version and build number that went live. As with Play, the console is
   the authority on which numbers are used up, not any file in this repo.

---

## Sources

Verified 7 September 2026:

- [Flutter — Build and release an iOS app](https://docs.flutter.dev/deployment/ios)
- [Apple — Upcoming requirements (SDK minimums)](https://developer.apple.com/news/upcoming-requirements/)
- [Apple — Updated age ratings in App Store Connect](https://developer.apple.com/news/?id=ks775ehf)
- [Apple — Age rating questionnaire now includes social media questions](https://developer.apple.com/news/?id=tlur8uvi)
- [App Store Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- [App Store screenshot sizes and guidelines (2026)](https://www.mobileaction.co/guide/app-screenshot-sizes-and-guidelines-for-the-app-store/)
- [Apple mandates Xcode 26 for App Store submissions](https://www.seasiainfotech.com/blog/apple-mandates-xcode-26-for-app-store-submissions)
- [Xcode 26 macOS requirements (Codemagic)](https://docs.codemagic.io/specs-macos/xcode-26-2/)
- [How to release your Flutter app on the iOS App Store](https://codewithandrea.com/articles/how-to-release-flutter-ios-app-store/)
