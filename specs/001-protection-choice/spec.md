# Feature Specification: MetroPaws Protection Choice

**Feature Branch**: `001-protection-choice`

**Created**: 2026-11-04

**Status**: Draft

**Input**: User description: "Kindly review these codes for the website and the app. We will launch an additional protection choice for our members like insurance (accident and burial). But we're not the provider, will just be the centralized coordinator, you'll see once you've developed these codes and translated into the website and app." (MetroPaws, with the Rev. 0 starter package based on MMS-ICP-001 Rev. 0 DRAFT, 30 Oct 2026)

**Decisions confirmed on 2026-11-04**

- The cover is for **pets**: pet accident cover and pet burial or cremation cover. It is not for the human members.
- MetroPaws is the **coordinator only**. A licensed insurer or authorised intermediary sells, prices, underwrites and pays claims.
- The work goes into the **existing** MetroPaws website and the **existing** MetroPaws member app. It does not replace them.
- **Phase 1** (information and preview) is built first. **Phase 2** (live coordination) is designed now but stays switched off until the release gates in `reference/PRODUCTION_RELEASE_GATES.md` (G1 to G7) are signed off.
- **Per pet, per plan term** (checked against the real system on 2026-11-04): each pet has its own Emergency Benefit for its own 365-day plan term, starting when that pet's plan is activated. The Protection Choice amount comes from that pet's Emergency Benefit only. There is no shared per-member amount.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Visitor learns about Protection Choice on the website (Priority: P1, Phase 1)

A pet owner visits the MetroPaws website. They see the three membership plans with the correct prices and benefits. They also see that a Protection Choice for pet accident and pet burial cover is **coming soon**. They can try an example calculator that shows how part of their yearly Emergency Benefit could pay towards a pet insurance premium, and how much they would top up. Nothing on the page looks like they can buy insurance today.

**Why this priority**: This is the public face of the feature and the only part allowed before the legal and insurer sign-offs. It lets MetroPaws test the message with real visitors.

**Independent Test**: Open the website's Protection Choice section on a phone and a desktop computer. Check the plan figures against the MetroPaws plan records. Run the calculator examples listed below and confirm that no button leads to buying, applying or paying.

**Acceptance Scenarios**:

1. **Given** a visitor on the website, **When** they view the plans, **Then** Standard shows ₱2,999 a year (or ₱300 a month), a ₱2,000 Wellness Benefit and a ₱300 Emergency Benefit; Deluxe shows ₱5,999 (₱600 a month), ₱4,000 and ₱900; Premium shows ₱9,999 (₱900 a month), ₱7,000 and ₱1,500.
2. **Given** the calculator is set to Standard with a ₱450 example premium and ₱0 already used, **When** the visitor looks at the result, **Then** it shows ₱300 from the allocation, a ₱150 top-up and ₱0 Emergency Benefit left.
3. **Given** Deluxe with a ₱450 premium and ₱0 used, **Then** it shows ₱450 from the allocation, ₱0 top-up and ₱450 left.
4. **Given** Premium with a ₱1,200 premium and ₱0 used, **Then** it shows ₱1,200 from the allocation, ₱0 top-up and ₱300 left.
5. **Given** Deluxe with a ₱700 premium and ₱400 already used, **Then** it shows ₱500 from the allocation, a ₱200 top-up and ₱0 left.
6. **Given** any page that mentions Protection Choice, **When** a visitor reads it, **Then** it says MetroPaws is not an insurer, cover is not yet available, and the calculator is an example only.

---

### User Story 2 - Member previews Protection Choice in the app (Priority: P1, Phase 1)

A signed-in MetroPaws member opens the app. A new Protection area shows each of their pets that holds a plan, with the pet's plan, how much of its Emergency Benefit is left, and a clear **Insurance: not active** status. They can open the same example calculator as on the website. A "coming soon" notice explains that pet accident and pet burial options will appear only after approvals.

**Why this priority**: Members are the people who will use the feature. A preview inside the app they already use builds awareness without making any promises.

**Independent Test**: Sign in with a test member account on each plan. Check that the Protection area shows that member's own plan, that the status always says not active, and that the calculator gives the same answers as the website for the same inputs.

**Acceptance Scenarios**:

1. **Given** a signed-in member whose pet is on Deluxe and has ₱400 of Emergency Benefit used, **When** they open Protection, **Then** they see that pet, Deluxe, "₱500 of ₱900 left" and "Insurance: not active".
2. **Given** that pet, **When** the member enters a ₱700 example premium, **Then** the result matches website scenario 5 (₱500 applied, ₱200 top-up, ₱0 left), because "already used" is filled in from the pet's real balance.
3. **Given** Phase 2 has not been approved, **When** the member looks for a way to apply, pay or elect cover, **Then** there is none; only "coming soon" information is shown.
4. **Given** a monthly member whose Emergency Benefit has not opened yet (it opens after 3 or 4 payments, depending on plan), **Then** the pet shows "not available yet" and ₱0 available.
5. **Given** a pet whose plan has expired, **Then** it shows "Renew to use Protection Choice" and ₱0 available.

---

### User Story 3 - Member asks the Member Protection Desk for help (Priority: P2, Phase 2, gated)

A member sends a request to the Member Protection Desk, for example a general question, help with documents, a policy-status question, a renewal or a complaint. MetroPaws staff receive it, reply, and the member can follow its status in the app.

**Why this priority**: Coordination is MetroPaws' role. A working help desk is the core of being the "centralised coordinator".

**Independent Test**: Submit a request from a test member account, handle it from a staff account, and confirm the member sees each status change and only their own requests.

**Acceptance Scenarios**:

1. **Given** a signed-in member, **When** they submit a request with a category and a short message, **Then** they get a reference number and the request appears in the staff queue.
2. **Given** a staff member updates the request, **When** the member checks it, **Then** they see the new status and the next step.
3. **Given** two different members, **When** each views their requests, **Then** neither can see the other's.

---

### User Story 4 - Member chooses Protection Choice and is referred to the insurer (Priority: P2, Phase 2, gated)

Once all release gates pass, a member can record their choice for a named pet: keep the full Emergency Benefit, or put part of it towards an approved pet accident or pet burial product. MetroPaws records the choice and refers the member to the licensed insurer. The insurer explains the product, takes the application, decides cover and handles claims. The app shows the status at each step, and shows "active" only when the insurer has confirmed it in writing.

**Why this priority**: This is the full feature, but it can only exist after legal clearance, a signed insurer agreement and the finance controls are in place.

**Independent Test**: In a test environment with a test insurer connection, record a choice, move it through each status, and confirm that "active" appears only after a confirmed insurer record with a policy reference and start and end dates.

**Acceptance Scenarios**:

1. **Given** an eligible member and pet, **When** the member records a choice, **Then** the status is "Insurance request received" and no money moves.
2. **Given** a referral, **When** the insurer quotes, the member applies and the insurer confirms, **Then** the status moves step by step to "Policy active, confirmed by [insurer]" with the policy reference and dates.
3. **Given** the insurer declines, **Then** the status shows declined, any reserved allocation is released, and the member keeps their full Emergency Benefit.
4. **Given** a premium larger than the member's available allocation, **Then** the allocation covers what it can and the rest is shown as a member top-up paid through the insurer's approved payment route, not to MetroPaws unless legal counsel approves it.

---

### User Story 5 - Staff manage choices, referrals and the benefit ledger (Priority: P3, Phase 2, gated)

MetroPaws admins record and track member requests and help-desk cases. One admin proposes each allocation and a different admin approves it. Admins can produce a monthly reconciliation against the insurer's records.

**Why this priority**: The controls behind Stories 3 and 4. Needed before going live, but members don't see them directly.

**Independent Test**: With test staff accounts in each role, confirm that each role can do only its own tasks, that every money movement needs two different people, and that the monthly reconciliation balances.

**Acceptance Scenarios**:

1. **Given** a signed-in member (not an admin), **When** they try any staff action, **Then** they are refused.
2. **Given** an admin proposes a premium allocation, **When** the same admin tries to approve it, **Then** they are refused; a different admin must approve it.
3. **Given** a month's activity, **When** an admin runs the reconciliation, **Then** for each pet, Emergency claims plus premium allocations plus the amount left add up to that pet's Emergency Benefit for the term, and any mismatch with the insurer's records is listed.

---

### Edge Cases

- The member has already used part or all of their Emergency Benefit this year. Only the remainder can go to a premium, and the same peso is never counted twice.
- The premium is larger than the remaining allocation. The difference is a member top-up.
- The member pays monthly and the pet's Emergency Benefit hasn't opened yet (Agreement §5.5: after 3, 3 or 4 payments for Standard, Deluxe or Premium). That pet can't use Protection Choice until it opens.
- The member has more than one pet. Each pet has its own Emergency Benefit; one pet's amount can never pay towards another pet's cover.
- The member wants both pet accident and pet burial cover for the same pet. Both draw on that pet's one Emergency Benefit.
- Emergency claims and premiums compete for the same money. Once part of the Emergency Benefit goes to a premium, less is left for emergency claims, and the other way round. The member must be told this before choosing.
- The insurer declines, the member cancels, or the policy lapses or is refunded. Reserved or committed amounts are reversed only on verified evidence and go back to that pet's Emergency Benefit for the same plan term.
- The pet's plan term ends, or the plan is renewed or upgraded. Existing rules give the pet a fresh Emergency Benefit and nothing carries over. How this lines up with the insurer's policy year is a Phase 2 decision (research R9).
- The member wants to upgrade the pet's plan mid-term after part of the Emergency Benefit has gone to a premium. Under existing rules, an upgrade is only allowed while benefits are untouched, so it would be blocked. Phase 2 decision (research R9).
- The pet's plan has expired. Protection Choice is unavailable until it is renewed.
- Pet burial or cremation turns out to be a service, not insurance (to be confirmed under gate G2). It then sits outside the insurance referral flow and follows normal MetroPaws service rules.
- Amounts with centavos (for example ₱450.50) are calculated exactly, with no rounding drift.

## Requirements *(mandatory)*

### Functional Requirements

**Phase 1: information and preview (allowed now)**

- **FR-001**: The website MUST show a Protection Choice "coming soon" section inside the existing MetroPaws website, using the existing site's look, navigation and sign-up links.
- **FR-002**: The website and app MUST show plan fees and benefits only from the MetroPaws plan records (one source), so the figures cannot differ between the website, the app and the back office.
- **FR-003**: The website and app MUST provide an example calculator with three inputs: plan, example premium, and Emergency Benefit already used. It MUST show the allocation, amount already used, amount available, amount applied, amount left and member top-up.
- **FR-004**: The calculator MUST follow the no-double-counting rule: amount applied plus amount left equals amount available, and amount applied plus top-up equals the premium.
- **FR-005**: The calculator MUST cap "already used" at the plan's allocation and MUST NOT accept negative amounts.
- **FR-006**: The website and app MUST NOT offer any way to buy, apply for, pay for or activate insurance in Phase 1.
- **FR-007**: All member-facing wording MUST follow the approved wording list. MUST use: "Insurance request received", "Referred to licensed insurance partner", "Pending insurer confirmation", "Policy active, confirmed by [insurer]". MUST NOT use: "You are insured", "Claim approved", "No out-of-pocket", "Guaranteed coverage", "MetroPaws insurance".
- **FR-008**: The app MUST add a Protection area for signed-in members showing, for each of their pets that holds a plan, the plan, the Emergency Benefit total, used and left for the current plan term, any "not available yet" or "expired" state, and an insurance status of "not active".
- **FR-009**: All Protection Choice features MUST be controlled by on/off switches that only an authorised person can change, all set to off for live features until the release gates pass.

**Phase 2: live coordination (designed now, switched off until gates G1 to G7 pass)**

- **FR-010**: Members MUST be able to send Member Protection Desk requests and follow their status. Staff MUST be able to receive, assign, update and close them.
- **FR-011**: Members MUST be able to record a Protection Choice for a named pet and a product type (pet accident, or pet burial/cremation), with the notice and consent wording approved under gate G4.
- **FR-012**: The system MUST track each referral through these statuses: received, referred, quoted, applied, underwriting, premium pending, pending verification, active; plus declined, cancelled, expired and suspended.
- **FR-013**: The system MUST show a policy as active only with a confirmed insurer record that includes the policy reference, the insured pet, the product, and the start and end dates.
- **FR-014**: The system MUST keep a permanent record of every Emergency Benefit movement (used, reserved, released, premium committed, refund reversed). Records are never edited or deleted; corrections are new, opposite entries.
- **FR-015**: Every money movement MUST be proposed by one admin and approved by a different admin. The money movements are: committing an allocation to a premium, and reversing a committed allocation after a verified refund. Releasing a reservation is not a money movement (no money has left MetroPaws): one admin can do it, and it happens automatically when a request is declined or cancelled.
- **FR-016**: The system MUST calculate all amounts on the server and MUST NOT trust amounts sent from the website or app.
- **FR-017**: Members MUST see only their own records. Only MetroPaws admins may handle requests, cases and money.
- **FR-018**: The system MUST log who did what and when, for every change to choices, statuses, ledger entries and switches.
- **FR-019**: The system MUST produce a monthly reconciliation of allocations against the insurer's records and list any differences.
- **FR-020**: Pet and member details shared with the insurer MUST be limited to what the insurer needs and MUST be covered by the approved privacy notice and data-sharing agreement.

### Key Entities *(include if feature involves data)*

- **Plan** (existing): the approved plans, with yearly and monthly fee, Wellness Benefit, Emergency Benefit amount, and how many monthly payments open each benefit.
- **Member** (existing): the account holder. Owns one or more pets.
- **Pet** (existing): holds its own plan, plan start date and 365-day term, and its own Emergency Benefit balance. Only the fields the insurer needs are shared.
- **Protection Choice (election)**: a member's recorded choice for a pet, product type and plan term, with the notice and consent version, time and status.
- **Insurance Referral**: the link to the insurer's process, holding the insurer, product type, insurer application reference, current status, and the confirmed policy reference and dates.
- **Protection Allocation**: an amount of one pet's Emergency Benefit reserved or committed to a premium, for one plan term. It is counted together with Emergency claims so the two can never exceed the pet's Emergency Benefit. It holds the proposer, approver and transfer reference.
- **Assistance Case**: a Member Protection Desk request, holding the category, message, status, assigned staff member and next step.
- **Insurer Registry**: the approved insurers and intermediaries, holding their licence check, product types, service levels, contract dates and active or suspended status.
- **Feature Switch**: the on/off controls for each Protection Choice capability, with who changed each one and when.
- **Audit Event**: who did what, when, and what changed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All 3 plans show the correct fees and benefits on the website and in the app, checked line by line against the MetroPaws plan records, with zero differences.
- **SC-002**: The calculator gives the expected result for 100% of the acceptance scenarios on the website and in the app, and both give the same answer for the same inputs.
- **SC-003**: In a test with at least 5 people new to the feature, at least 4 correctly say that insurance is "not yet available" and "not sold by MetroPaws" after viewing the section.
- **SC-004**: Zero banned phrases (FR-007) appear on any page or screen. Checked by an automated scan and a legal review.
- **SC-005**: The Protection section works on phone and desktop screen sizes without sideways scrolling, and visitors can reach the calculator in 2 taps or fewer from the home page.
- **SC-006**: Phase 2 only: 100% of "active" policies in test runs have a matching confirmed insurer record. Zero active statuses come from an election, quote or payment alone.
- **SC-007**: Phase 2 only: each monthly reconciliation in testing balances to the centavo, and every difference is listed.
- **SC-008**: Phase 2 only: in role tests, 0 cases where a member or staff member sees or changes something their role doesn't allow.

## Assumptions

- The plan figures in the starter package match the live metropaws.ph site and the MetroPaws plan records, as checked on 2026-11-04. The plan records are the single source.
- The amount is per pet and per plan term, under the existing benefit rules (confirmed from the system, not assumed).
- A member can put one pet's Emergency Benefit towards both pet accident and pet burial cover for that pet, as long as the total stays within that pet's balance.
- Nothing carries over between plan terms (existing rule: every renewal replaces benefits).
- Top-ups are paid through the insurer's approved payment route. MetroPaws does not collect premiums unless legal counsel approves it in writing (gate G5).
- The existing member sign-in on the website and app is reused. No separate login is created for this feature.
- Members use the existing Android app. The iOS app is not yet released; it should work there too when it is.
- English only for this release.
- The Phase 2 insurer connection depends on whatever the chosen insurer offers (an online connection, a portal, or files). The design must handle all three.
- At least two MetroPaws admins will be available to run and test the Phase 2 staff features (two-person approval needs two people).
