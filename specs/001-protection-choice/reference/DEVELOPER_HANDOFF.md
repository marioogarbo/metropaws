# Developer handoff: implementation decisions needed

**This package is working source code, but not a patch to the current MetroPaws system.** To integrate it properly, obtain from the MetroPaws website/app developer:

1. Existing website stack and access (WordPress, PHP, React, Next.js, custom CMS, etc.).
2. Existing mobile app stack and navigation (React Native, Flutter, native Android/iOS, webview/PWA, etc.).
3. Current backend API authentication mechanism and member/pet/plan schemas.
4. Approved membership plan values, benefit activation rules and remaining balance calculation.
5. Approved Privacy Notice, member consent mechanism and current support/CRM system.
6. Licensed insurance partner API/portal details **only after** signed agreements and compliance approval.

## Suggested implementation order

1. Stage a **non-public** website preview with the plan cards and example calculator.
2. Validate the plan fees, current benefits, member-facing terminology and legal copy.
3. Add a read-only **My Protection** dashboard to the existing app using sample data.
4. Build secure server-side member entitlement/ledger and CSR case modules.
5. Complete legal/insurer gates, signed documents and member election forms.
6. Only then enable actual insurer coordination, reconciled allocations and insurer-confirmed policy status.

## Acceptance criteria

- All 3 plans show correct annual fees, monthly options and Wellness/Emergency Benefits.
- Insurance feature is visibly **coming soon** and does not look already active.
- No double counting when part of Emergency Benefit has already been used.
- Standard example ₱450 premium: ₱300 allocation + ₱150 top-up + ₱0 remaining.
- Deluxe example ₱450 premium: ₱450 allocation + ₱0 top-up + ₱450 remaining.
- Premium example ₱1,200 premium: ₱1,200 allocation + ₱0 top-up + ₱300 remaining.
- Invalid, negative or excessive emergency usage is rejected/clamped in preview; production API rejects it.
- Member cannot see another member's records (production RBAC).
- No active insurance status without authenticated insurer evidence.
- Member support demo cannot be mistaken for a real submitted request.
- Responsive layout works on desktop and mobile browsers.
- Existing MetroPaws membership activation and provider authorization logic remains unchanged unless formally revised.
