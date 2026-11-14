# API Contract: Protection Choice (additions to `backend/`)

Schemas go in `app/schemas/protection_choice.py` (re-exported from `app/schemas/__init__.py`). Routes go in `app/routers/protection_choice.py`, with the settings routes in `app/routers/settings.py`.

- Money values are **integer centavos**.
- Errors use FastAPI's `{"detail": "..."}`, worded in plain English so the app can show the message as it is (the existing pattern for 409s).
- Regenerate `tests/routes_snapshot.json` after adding routes.

## Phase 1 (build now)

### `GET /protection-choice/preview` (public)

Query: `plan_id` (uuid), `premium_centavos` (int, 0 to 2,000,000), `used_centavos` (int, ≥ 0, default 0)

```json
{
  "plan_id": "…", "plan_name": "Deluxe",
  "allocation_centavos": 90000, "used_centavos": 40000,
  "available_centavos": 50000, "applied_centavos": 50000,
  "topup_centavos": 20000, "remaining_centavos": 0,
  "used_was_capped": false,
  "insurance_status": "not_active"
}
```

- `used_centavos` above the allocation is **capped**, and `used_was_capped: true` is returned. The preview never refuses a typed value.
- A negative or non-integer value gets `422`.
- An unknown or inactive plan gets `404`.
- Returns `404` while `protection_choice_preview_enabled` is off.

### `GET /members/me/protection-choice` (`require_member`)

```json
{
  "insurance_status": "not_active",
  "pets": [
    {
      "pet_id": "…", "pet_name": "Mochi", "plan_name": "Deluxe",
      "plan_status": "active", "plan_expires_at": "2027-03-01T00:00:00+08:00",
      "emergency_vested": true, "membership_status_label": null,
      "emergency_wallet_centavos": 90000, "emergency_used_centavos": 40000,
      "emergency_pending_centavos": 0, "emergency_remaining_centavos": 50000
    }
  ]
}
```

- Lists only the caller's own pets that hold a plan, using the same figures as `GET /members/me/wallet`.
- Returns `404` while the switch is off.

### Settings

| Route | Guard | Body / response |
|---|---|---|
| `GET /settings/mobile-config` | public (existing) | **adds** `protection_choice_preview_enabled: bool` (an addition, so old apps are unaffected) |
| `GET /settings/protection-choice` | public | `{ "preview_enabled": bool, "desk_enabled": bool, "requests_enabled": bool }` |
| `PUT /admin/settings/protection-choice` | `require_admin` | same body. Turning on `desk_enabled` or `requests_enabled` also needs a `gate_reference` string, which is stored on the `app_settings` row note and in the server log. |

## Phase 2 (designed now; every route returns `403` with "Protection Choice is not available yet" while its switch is off)

### Member routes (`require_member`; always limited to the caller's own records)

| Method and path | Switch | Purpose |
|---|---|---|
| `GET /members/me/protection-choice` | — | adds `requests[]` per pet, with status and the policy only once it is `active` |
| `POST /members/me/protection-choice/requests` | requests | Body: `pet_id`, `product_type`, `notice_version`, `consent_version`. Refused with `409` if the plan has expired, the Emergency pool hasn't vested, or this pet already has an open request for this product this term. |
| `POST /members/me/protection-choice/requests/{id}/cancel` | requests | Only before `active` |
| `GET /members/me/protection-choice/cases` | desk | List |
| `POST /members/me/protection-choice/cases` | desk | Body: `category`, `message`, optional `request_id` |

### Admin routes (`require_admin`; website pages under `app/admin/(protected)/protection-choice/`)

| Method and path | Purpose |
|---|---|
| `GET /admin/protection-choice/requests`, `GET …/requests/{id}` | Queue and detail, with the event history |
| `POST /admin/protection-choice/requests/{id}/status` | Move to the next allowed status (`409 INVALID_TRANSITION` otherwise) |
| `POST /admin/protection-choice/requests/{id}/evidence` | Upload the insurer's confirmation (multipart `evidence`, via `save_upload`) |
| `POST /admin/protection-choice/requests/{id}/activate` | Needs `policy_ref`, `policy_starts_on`, `policy_ends_on`, the evidence already uploaded, and a **different admin** from the one who proposed the allocation |
| `POST /admin/protection-choice/allocations` | Propose (reserve). Header `Idempotency-Key` required. The amount is worked out on the server. |
| `POST /admin/protection-choice/allocations/{id}/approve` | Commit. `409 SAME_PERSON` if the approver also proposed it. Needs a `payout_reference`. |
| `POST /admin/protection-choice/allocations/{id}/release` | Release a reservation (one admin; no money has moved) |
| `POST /admin/protection-choice/allocations/{id}/reverse` | Ask to reverse a committed amount after a verified refund. Multipart `evidence` (the insurer's refund evidence) and a `note` are required. The allocation becomes `reversal_pending` and still counts as used. |
| `POST /admin/protection-choice/allocations/{id}/reverse/confirm` | A **different** admin confirms the reversal (`409 SAME_PERSON` otherwise). The amount goes back to the pet's Emergency Benefit. |
| `GET /admin/protection-choice/reconciliation?month=YYYY-MM` | Monthly reconciliation (form F03): allocations against insurer records, with differences listed |
| `GET/POST/PATCH /admin/protection-choice/insurers` | Insurer registry (form F05) |
| `POST /admin/protection-choice/insurer-events/{id}/review` | Mark a stored insurer event as reviewed, with a note |
| `GET/PATCH /admin/protection-choice/cases` | Help-desk queue |

### Insurer events (only after a signed agreement and `channel = webhook`)

`POST /integrations/insurers/{insurer_id}/events`

- **Signature:** HMAC-SHA256 over `timestamp + "." + raw_body`, sent in `X-Signature`. It is checked **before any database write** (same rule as the PayMongo webhook).
- **Freshness:** `X-Timestamp` must be within 5 minutes, and a repeated `event_id` is refused.
- **Event types:** `quoted`, `application_received`, `declined`, `policy_issued`, `cancelled`, `lapsed`, `refunded`.
- An event moves the request **at most to `pending_verification`**. Making it `active` always needs the admin `activate` route.
- For a request that is already `active`, the events `cancelled`, `lapsed` and `refunded` don't change its status. They are stored "to review", and the request appears in the admin queue. An admin then moves it with the status route (`active → cancelled` or `active → expired`) and, if the insurer refunded a premium, asks for a reversal (two admins). Any other event that doesn't fit the request's current status is stored for review in the same way.
