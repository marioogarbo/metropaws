# Mandatory production release gates — do not bypass

This starter code is a prototype and is **not authorization to sell or administer insurance**.

## Gate G1 — Legal / regulatory

- [ ] Philippine insurance counsel reviews insurance solicitation/licensing boundary, compensation, premium credit/inducement and premium collection/routing.
- [ ] Written legal clearance for the specific Protection Choice allocation mechanism.
- [ ] Approved neutral website copy and CSR scripts; no premature insurance product promotion.

## Gate G2 — Insurer and product

- [ ] Insurance Commission authority and licensed intermediary details independently verified.
- [ ] Product classification verified: pet medical/accident, mortality, or non-insurance burial/cremation service.
- [ ] Actual premiums, exclusions, eligibility, waiting periods, claims process and renewals verified.

## Gate G3 — Commercial contract

- [ ] Signed agreement defining allowed MetroPaws coordination, service levels, responsibilities, termination, data sharing and refunds.
- [ ] Insurer/authorized channel handles regulated product explanations, applications, underwriting and claims.

## Gate G4 — Member documents

- [ ] Updated MP-CON-001 addendum and approved plan schedule.
- [ ] Approved MP-ICP-F01 election, clear notices and consent/legal basis for data sharing.
- [ ] Monthly payer activation and benefit-year rules integrated.

## Gate G5 — Finance

- [ ] Ledger tracks Emergency Benefit used, provisional reservation, premium committed, remaining Emergency Benefit, top-up and verified refund.
- [ ] Maker-checker controls and transaction-level idempotency tested.
- [ ] Premium money flow approved by insurer and legal counsel; no unapproved MetroPaws collection or remittance.
- [ ] No negative balances, no duplicate allocation, no unauthorized cross-period usage.

## Gate G6 — Privacy / security

- [ ] Production login, session handling, RBAC, audit logs, encryption, backup and incident response.
- [ ] Privacy notice, DPO review, data processing/sharing agreements as applicable.
- [ ] Insurer webhook signatures, replay prevention, audit evidence, retries and exception queue.
- [ ] Penetration test, threat model, secrets management, rate limits and monitoring.

## Gate G7 — Staff / systems

- [ ] CSR and SMM trained; only approved communications.
- [ ] No policy marked active without insurer confirmation and policy effective dates.
- [ ] Integration tests for declined applications, premium shortfall, top-up pending, refund, cancellation, lapse, partial Emergency Benefit usage, monthly activation restrictions.
- [ ] CEO/Board signs formal go-live approval.

**Until all gates pass:** the website may display only approved neutral "coming soon" information, and the app may provide non-transactional previews. Insurance enrollment, payments and premium allocation commitments must remain disabled.
