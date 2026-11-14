# Integration specification for MetroPaws developer

## A. Website

**Files:** `website/index.html`, `website/styles.css`, `website/app.js`, `website/assets/metropaws_logo.png`.

The website prototype is a self-contained reference. It is not a replacement for your live homepage or CMS. Integrate as new components/sections:

1. `Protection Choice — Coming Soon` on the homepage (neutral informational teaser only; no product offer).
2. Three membership cards: annual/monthly fee, Wellness Benefit, existing Emergency Benefit, and **proposed** Protection Choice allocation (same amount, not additional).
3. Example allocation calculator with **plan**, **hypothetical premium**, and **Emergency Benefit already used**.
4. FAQs clarifying that MetroPaws is not an insurer, and insurer products are not yet offered.
5. Official MetroPaws contact/registration CTA routed to the existing verified site flow.

**Do not** overwrite production CSS globally. In a CMS, scope the styles to a component root or embed the preview in a development-only page. Update all text against the latest approved Plan Schedule and legal review before publishing.

## B. Mobile app

**Files:** `mobile-app/App.js`, `mobile-app/src/protection.js`, `mobile-app/assets/metropaws_logo.png`.

Proposed member navigation:

- **Home:** approved membership plan, Wellness Benefit, actual available Emergency Benefit (production backend only), separate insurer-confirmed policy status.
- **Explore:** plan information and **hypothetical** calculator; no live product offer before legal approval.
- **Help:** administrative Member Protection Desk requests, case status, escalations. Demo currently stores tickets only in local React state.

When integrated into an existing app, use its current login/session provider, design system and API client. Never trust the client-supplied balance for financial decisions. The server must compute all monetary amounts and enforce entitlement rules.

## C. Proposed production service architecture (not implemented in demo)

```
Authenticated MetroPaws member
  ├── GET  /api/v1/me/protection                  [member's verified ledger/status]
  ├── POST /api/v1/me/protection/election         [record F01 intent only]
  ├── GET  /api/v1/me/protection/cases            [F04 administrative cases]
  ├── POST /api/v1/me/protection/cases            [new MPD case]
  └── GET  /api/v1/me/protection/policies         [insurer-confirmed read-only policy info]

Authorized insurer / intermediary channel
  └── insurer application/quotation/coverage API [only after agreement]

Finance / Admin service (role restricted, maker-checker)
  ├── POST /api/v1/internal/protection/reserve    [provisional only]
  ├── POST /api/v1/internal/protection/commit     [insurer evidence + finance check]
  ├── POST /api/v1/internal/protection/reverse    [verified refund/cancellation]
  └── GET  /api/v1/internal/protection/reconcile  [F03 monthly control]
```

These are **suggested production endpoints**, not operational APIs in the provided demo. Build them only after business rules and regulatory arrangements are approved.

## D. Suggested database entities

- `members`: member ID, membership period, plan ID, activation status (do not duplicate unnecessary PII).
- `pets`: pet ID linked to member; minimal insurer-required fields only.
- `protection_elections`: F01 reference, version, member/pet/period, choice, timestamp, consent/notice reference, election status.
- `insurance_referrals`: F02 reference, insurer/intermediary ID, product classification, referral date, insurer application reference, **insurer-confirmed** status/effective/expiry dates.
- `protection_ledger_entries`: immutable entry ID, member/pet/period, type (`EMERGENCY_USED`, `RESERVED`, `RESERVATION_RELEASED`, `PREMIUM_COMMITTED`, `REFUND_REVERSED`), amount in **centavos**, source reference, maker/checker IDs, timestamps.
- `assistance_cases`: F04 reference, category, status, assigned CSR, next action, insurer escalation reference, no unnecessary medical records.
- `insurer_registry`: F05 due diligence, verified authority, product class, SLA, contract expiry, active/suspended status.
- `audit_events`: actor, role, action, before/after hashes, source IP/device metadata as legally appropriate, timestamp.

Use integer centavos or a proper fixed-point decimal library, database transactions, row locking, unique idempotency keys, and immutable ledger entries. Do not use floating-point for production financial postings.

## E. Required policy status model

`INQUIRY → REFERRED → QUOTED → APPLIED → UNDERWRITING → PREMIUM_PENDING → PENDING_VERIFICATION → ACTIVE`

Alternative terminal/exception states: `DECLINED`, `CANCELLED`, `EXPIRED`, `SUSPENDED`.

`ACTIVE` requires an authenticated insurer-issued confirmation, policy reference, insured pet, product ID, effective and expiry dates, and authorized finance posting. An application, quote, premium reservation or member election is never sufficient.

## F. Authorization and segregation

- **Member:** view only their own records; initiate election/assistance requests.
- **CSR:** neutral information, verify membership, record F01, track F02/F04; cannot commit funds or approve insurance claims.
- **Finance maker:** verify approved premium and permissible payment route; create proposed ledger movement.
- **Finance checker:** independently approve/reconcile commitment and refund.
- **Legal/Compliance:** release gates, partner and marketing approval.
- **Insurer:** official coverage/claim determinations; cannot alter MetroPaws ledger directly.
- **DPO/IT:** privacy access, retention, encryption, incident response.

## G. Member-facing wording

Use **"Insurance request received"**, **"Referred to licensed insurance partner"**, **"Pending insurer confirmation"**, **"Policy active — confirmed by [insurer]"** (only with evidence).

Never use **"You are insured"**, **"Claim approved"**, **"No out-of-pocket"**, **"Guaranteed coverage"**, or **"MetroPaws insurance"** unless the specific statement is independently authorized and factually supported.

## H. Operational ownership

- CEO/Board: commercial model and go-live authorization.
- Legal/Compliance: licensing, insurance compensation, premium-credit legality, member disclosures.
- Finance: allocations, top-ups, insurer reconciliation, exceptions.
- CSR/MPD: cases, reminders, neutral referral and coordination.
- IT/DPO: app security, API integration, data-sharing arrangements, audit trails.

Reference: MMS-ICP-001 Rev.0 DRAFT, especially §§5, 7, 8, 9, 10 and Annexes F01–F05.
