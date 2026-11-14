# Data Model: MetroPaws Protection Choice

**Feature**: `001-protection-choice` | **Date**: 2026-11-04 | **Spec**: [spec.md](./spec.md)

House rules apply (`backend/CLAUDE.md`):

- Money is **integer centavos**.
- Primary keys use `gen_uuid`.
- New tables are created by `create_all`. Changes to existing tables need a step in `scripts/migrate.py`.
- Event tables are append-only and never edited.

## Existing tables this feature reads (unchanged in Phase 1)

| Table | Fields used |
|---|---|
| `plans` | `name` (`Standard`/`Deluxe`/`Premium`), `price`, `price_monthly`, `emergency_wallet_centavos` (30000 / 90000 / 150000), `vesting_emergency_payments` (3 / 3 / 4) |
| `pets` | `id`, `member_id`, `plan_id`, `plan_activated_at` (term = 365 days from here) |
| `reimbursements` (via `reimbursement_utils.wallet_usage`) | Emergency used and pending for the pet's current term |
| `subscriptions` | monthly payers; whether the Emergency pool has vested |
| `app_settings` | key/value feature switches |

## Phase 1: build now

**No new tables.** Three `app_settings` rows are added by `scripts/seed.py` (idempotent, insert only if missing). Each defaults to `"false"`:

| Key | Phase | Gate needed to turn on |
|---|---|---|
| `protection_choice_preview_enabled` | 1 | Legal approves the wording (G1, information only) |
| `protection_choice_desk_enabled` | 2 | G1, G6, G7 |
| `protection_choice_requests_enabled` | 2 | G1 to G7 |

**Calculation** (`app/domain/protection_choice.py`; all inputs and outputs in centavos):

```
available = plan.emergency_wallet_centavos − used          (used is capped to 0..allocation)
applied   = min(available, premium)
topup     = premium − applied
remaining = available − applied
```

For a signed-in member's pet:

- `used` = Emergency **used + pending** from `wallet_usage`.
- A pet whose Emergency pool **hasn't vested** has `available = 0`, and the server returns the vesting label.
- A pet whose plan **has expired** has `available = 0`, and the server returns `plan_status = expired`.

## Phase 2: designed now, switched off until gates G1 to G7 pass

### `insurers` (form F05)

| Field | Type | Rules |
|---|---|---|
| id, name | | |
| ic_authority_ref | str | Insurance Commission licence number, checked by hand before `active` |
| product_types | str[] | `pet_accident`, `pet_burial_cremation` |
| channel | enum | `webhook`, `manual`, `file_import` |
| webhook_secret_ref | str, null | the **name** of an environment variable, never the secret itself (and add that name to the `deploy.ps1` allowlist) |
| contract_start, contract_end | date | |
| status | enum | `pending_review`, `active`, `suspended`, `terminated` |

### `protection_requests` (forms F01 + F02 combined: one row per pet, product and term)

| Field | Type | Rules |
|---|---|---|
| id, reference | | reference like `PC-2026-<8 chars>` (same pattern as receipt numbers) |
| member_id, pet_id | fk | the pet must belong to the member |
| term_started_at | timestamp | copy of `pets.plan_activated_at` when the request is made |
| product_type | enum | `pet_accident`, `pet_burial_cremation` |
| insurer_id | fk, null | set on referral; the insurer must be `active` |
| status | enum | see below |
| premium_centavos | int, null | **taken from the insurer's quote only**, never from the member |
| insurer_application_ref | str, null | |
| policy_ref, policy_starts_on, policy_ends_on | | all required before `active` |
| evidence_url | str, null | the insurer's confirmation, uploaded via `storage.save_upload` (PDF or image); required before `active` |
| notice_version, consent_version | str | must equal the approved current versions (same pattern as `CURRENT_AGREEMENT_VERSION`) |
| confirmed_by, confirmed_at | fk admin, timestamp | required for `active` |

**Allowed status changes** (anything else returns `409 INVALID_TRANSITION`):

```
received → referred → quoted → applied → underwriting → premium_pending → pending_verification → active
quoted … pending_verification → declined
any status before active → cancelled
active → expired | suspended | cancelled
```

A request that is `active` but past its `policy_ends_on` date is shown to the member as expired, even if no insurer event has arrived. This is worked out when the data is read (like `plan_status`), not stored. An admin still records the stored change (`active → expired`).

### `protection_request_events` (append-only)

`request_id`, `from_status`, `to_status`, `actor_id`, `note`, `created_at`. Works the same way as `reimbursement_events`.

### `protection_allocations` (money; counted in the pet's Emergency pool)

| Field | Type | Rules |
|---|---|---|
| id | uuid | |
| request_id, pet_id | fk | |
| term_started_at | timestamp | must equal the pet's current `plan_activated_at` |
| amount_centavos | int | > 0; worked out on the server as `min(remaining Emergency, premium)` |
| status | enum | `reserved`, `committed`, `reversal_pending`, `released`, `reversed` |
| proposed_by | fk admin | |
| approved_by | fk admin, null | **must differ from `proposed_by`** (`409 SAME_PERSON`); required to move to `committed` |
| payout_reference | str, null | the manual transfer reference to the insurer; required once `committed` |
| reversal_requested_by | fk admin, null | the admin who asks for a reversal |
| reversal_evidence_url | str, null | the insurer's refund evidence, uploaded via `storage.save_upload`; required to ask for a reversal |
| reversed_by | fk admin, null | **must differ from `reversal_requested_by`** (`409 SAME_PERSON`) |
| idempotency_key | str, unique | a repeated request returns the first result |

**Change to `reimbursement_utils.wallet_usage`:** add `reserved` allocations to Emergency **pending**, and `committed` and `reversal_pending` allocations to Emergency **used** (a reversal keeps counting until a second admin confirms it), for the same pet and term, inside the same `with_for_update()` lock.

That gives one pool, one lock and one "remaining" figure, so a peso can't be spent twice:

```
claims used + claims pending + allocations reserved + allocations committed or reversal_pending ≤ emergency_wallet_centavos
```

Side effect to accept or design around (research R9): any allocation makes `benefits_untouched` false, which blocks a mid-term upgrade.

### `protection_allocation_events` (append-only)

`allocation_id`, `from_status`, `to_status`, `actor_id`, `note`, `created_at`.

### `insurer_events` (events received from an insurer's webhook)

| Field | Type | Rules |
|---|---|---|
| insurer_id, event_id | | unique together; a repeated `event_id` is refused |
| request_id | fk, null | the request the event is about |
| event_type | enum | `quoted`, `application_received`, `declined`, `policy_issued`, `cancelled`, `lapsed`, `refunded` |
| received_at | timestamp | |
| reviewed_by, reviewed_at, review_note | fk admin, timestamp, str; all null | set when an admin reviews an event that didn't change the status (see `contracts/api.md`) |

Rows are never deleted. Apart from the three review fields, they are never edited.

### `assistance_cases` and `assistance_case_events` (form F04)

| Field | Type | Rules |
|---|---|---|
| id, reference | | |
| member_id | fk | |
| request_id | fk, null | |
| category | enum | `general`, `documents`, `policy_status`, `renewal`, `complaint` |
| message | text | at most 1,000 characters; the form warns against entering medical details |
| status | enum | `open`, `in_progress`, `waiting_on_member`, `escalated_to_insurer`, `resolved`, `closed` |
| assigned_to | fk admin, null | |

Events are append-only. Each status change also creates an in-app notification and a best-effort email, like `reimbursement_utils.notify_status`.

### Account deletion

`app/domain/account_deletion.py` must learn the new tables:

- `protection_requests`, allocations and their events are **financial records**: keep them, with the member anonymised.
- `assistance_cases.message` is **personal**: clear it.
- Update `website/app/delete-account/page.tsx` to match (house rule: the two lists must stay in step).
