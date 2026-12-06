from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import auth as auth_utils
from app import models
from app import schemas
from app.database import get_db
from app.datetime_utils import aware
from app.domain.pricing_utils import (
    PACK_DISCOUNT_ENABLED_KEY,
    PACK_DISCOUNT_PERCENT_KEY,
    pack_discount_settings,
)

router = APIRouter(tags=["settings"])

PAYMENTS_ENABLED_KEY = "payments_enabled"
FOUNDING_50_ENABLED_KEY = "founding_50_enabled"
FOUNDING_50_LIMIT_KEY = "founding_50_limit"
# Booking/sessions are on standby until partner clinics exist (client decision
# 2026-07-09). Default false — flipping this row re-shows the mobile Book tab
# without an app release.
BOOKING_ENABLED_KEY = "booking_enabled"
# Kill-switch for the "MetroPaws pays the provider directly" reimbursement
# option (scheduled/non-emergency categories only — see
# reimbursement_utils.is_direct_pay_eligible_category). Default false until
# admin explicitly turns it on.
DIRECT_PROVIDER_PAYMENT_ENABLED_KEY = "direct_provider_payment_enabled"


def get_booking_enabled(db: Session) -> bool:
    row = db.query(models.AppSetting).filter(
        models.AppSetting.key == BOOKING_ENABLED_KEY
    ).first()
    return row.value == "true" if row else False


def get_direct_provider_payment_enabled(db: Session) -> bool:
    row = db.query(models.AppSetting).filter(
        models.AppSetting.key == DIRECT_PROVIDER_PAYMENT_ENABLED_KEY
    ).first()
    return row.value == "true" if row else False


# Shown verbatim in-app while online payment is switched off. The app's
# _friendlyPlanError rewrites any message mentioning a provider, config or
# environment, so both must avoid those words to reach the member as written.
#
# Which one a member sees depends on whether an admin has uploaded a QR code:
# telling someone to "scan one of our QR codes" when there are none would send
# them looking for something that is not there.
MANUAL_PAYMENT_MESSAGE = (
    "Online payment is paused for now. Please pay by QR in the MetroPaws app: "
    "open your pet's plan, scan one of our QR codes and pay the exact amount "
    "shown, then send your proof of payment to MetroPaws. If you can't see the "
    "QR codes, update the app. We'll activate the plan once your payment is "
    "confirmed."
)
CONTACT_FOR_PAYMENT_MESSAGE = (
    "Online payment is paused for now. Please contact MetroPaws to arrange "
    "payment, and our team will activate your pet's plan."
)


def active_payment_qr_methods(db: Session) -> list[models.PaymentQrMethod]:
    return (
        db.query(models.PaymentQrMethod)
        .filter(models.PaymentQrMethod.is_active == True)  # noqa: E712
        .order_by(models.PaymentQrMethod.sort_order, models.PaymentQrMethod.created_at)
        .all()
    )


def manual_payment_message(db: Session) -> str:
    """The pay-outside-the-app instruction for a member, while payments are off."""
    if active_payment_qr_methods(db):
        return MANUAL_PAYMENT_MESSAGE
    return CONTACT_FOR_PAYMENT_MESSAGE


def get_payments_enabled(db: Session) -> bool:
    row = db.query(models.AppSetting).filter(
        models.AppSetting.key == PAYMENTS_ENABLED_KEY
    ).first()
    return row.value == "true" if row else True


def get_founding_50_enabled(db: Session) -> bool:
    row = db.query(models.AppSetting).filter(
        models.AppSetting.key == FOUNDING_50_ENABLED_KEY
    ).first()
    return row.value == "true" if row else True


def get_founding_50_limit(db: Session) -> int:
    row = db.query(models.AppSetting).filter(
        models.AppSetting.key == FOUNDING_50_LIMIT_KEY
    ).first()
    return int(row.value) if row else 50


def get_founding_50_claimed(db: Session) -> int:
    return db.query(models.Member).filter(models.Member.is_founding == True).count()


@router.get("/settings/payments-enabled", response_model=schemas.PaymentsEnabledOut)
def read_payments_enabled(db: Session = Depends(get_db)):
    return {"payments_enabled": get_payments_enabled(db)}


def open_payment_proof(
    db: Session, member: models.Member, pet_id: str
) -> models.PaymentProofSubmission | None:
    """The pet's latest proof of payment, while it still needs the member's
    attention: pending (wait, don't pay again) or rejected (pay or resend).
    None once it is confirmed, or for a pet that is not this member's."""
    latest = (
        db.query(models.PaymentProofSubmission)
        .filter(
            models.PaymentProofSubmission.pet_id == pet_id,
            models.PaymentProofSubmission.member_id == member.id,
        )
        .order_by(models.PaymentProofSubmission.created_at.desc())
        .first()
    )
    if latest is None or latest.status == models.PaymentProofStatus.confirmed:
        return None
    if latest.status == models.PaymentProofStatus.rejected and _plan_granted_since(latest):
        return None
    return latest


def _plan_granted_since(proof: models.PaymentProofSubmission) -> bool:
    """The pet got a plan (in person, or online) after this proof was
    reviewed, so its rejection is old news and must not greet the member
    again at their next renewal."""
    activated_at = proof.pet.plan_activated_at if proof.pet else None
    if activated_at is None or proof.reviewed_at is None:
        return False
    return aware(activated_at) > aware(proof.reviewed_at)


@router.get("/settings/pay-by-qr", response_model=schemas.PayByQrOut)
def read_pay_by_qr(
    pet_id: str | None = None,
    current_user: models.User = Depends(auth_utils.get_current_user),
    db: Session = Depends(get_db),
):
    """The QR codes a member scans to pay for a plan while online payment is
    off. Empty while online payment is on, so the app never offers two ways
    to pay at once. With `pet_id`, also that pet's open proof of payment."""
    payments_enabled = get_payments_enabled(db)
    methods = [] if payments_enabled else active_payment_qr_methods(db)
    member = current_user.member
    proof = open_payment_proof(db, member, pet_id) if pet_id and member else None
    return {
        "payments_enabled": payments_enabled,
        "message": manual_payment_message(db),
        "methods": methods,
        "proof": proof,
    }


@router.put(
    "/admin/settings/payments-enabled",
    response_model=schemas.PaymentsEnabledOut,
)
def update_payments_enabled(
    payload: schemas.PaymentsEnabledUpdate,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    row = db.query(models.AppSetting).filter(
        models.AppSetting.key == PAYMENTS_ENABLED_KEY
    ).first()
    new_value = "true" if payload.payments_enabled else "false"
    if row:
        row.value = new_value
    else:
        db.add(models.AppSetting(key=PAYMENTS_ENABLED_KEY, value=new_value))
    db.commit()
    return {"payments_enabled": payload.payments_enabled}


@router.get("/settings/mobile-config", response_model=schemas.MobileConfigOut)
def read_mobile_config(db: Session = Depends(get_db)):
    """Feature flags the mobile app reads at startup."""
    return {
        "booking_enabled": get_booking_enabled(db),
        "direct_provider_payment_enabled": get_direct_provider_payment_enabled(db),
    }


@router.put(
    "/admin/settings/booking-enabled",
    response_model=schemas.MobileConfigOut,
)
def update_booking_enabled(
    payload: schemas.BookingEnabledUpdate,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    row = db.query(models.AppSetting).filter(
        models.AppSetting.key == BOOKING_ENABLED_KEY
    ).first()
    new_value = "true" if payload.booking_enabled else "false"
    if row:
        row.value = new_value
    else:
        db.add(models.AppSetting(key=BOOKING_ENABLED_KEY, value=new_value))
    db.commit()
    return {
        "booking_enabled": payload.booking_enabled,
        "direct_provider_payment_enabled": get_direct_provider_payment_enabled(db),
    }


@router.put(
    "/admin/settings/direct-provider-payment",
    response_model=schemas.MobileConfigOut,
)
def update_direct_provider_payment_enabled(
    payload: schemas.DirectProviderPaymentUpdate,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    row = db.query(models.AppSetting).filter(
        models.AppSetting.key == DIRECT_PROVIDER_PAYMENT_ENABLED_KEY
    ).first()
    new_value = "true" if payload.direct_provider_payment_enabled else "false"
    if row:
        row.value = new_value
    else:
        db.add(models.AppSetting(key=DIRECT_PROVIDER_PAYMENT_ENABLED_KEY, value=new_value))
    db.commit()
    return {
        "booking_enabled": get_booking_enabled(db),
        "direct_provider_payment_enabled": payload.direct_provider_payment_enabled,
    }


@router.get("/settings/founding-50", response_model=schemas.Founding50Out)
def read_founding_50(db: Session = Depends(get_db)):
    return schemas.Founding50Out(
        enabled=get_founding_50_enabled(db),
        limit=get_founding_50_limit(db),
        claimed=get_founding_50_claimed(db),
    )


@router.get("/settings/pack-discount", response_model=schemas.PackDiscountOut)
def read_pack_discount(db: Session = Depends(get_db)):
    """Current multi-pet Pack Discount settings (see pricing_utils.py — the
    ONLY place the discount rule and its price math live). Public: the same
    information is already implied by /payments/quotes and the marketing FAQ."""
    enabled, percent = pack_discount_settings(db)
    return {"enabled": enabled, "percent": percent}


@router.put("/admin/settings/pack-discount", response_model=schemas.PackDiscountOut)
def update_pack_discount(
    payload: schemas.PackDiscountUpdate,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    for key, val in [
        (PACK_DISCOUNT_ENABLED_KEY, "true" if payload.enabled else "false"),
        (PACK_DISCOUNT_PERCENT_KEY, str(payload.percent)),
    ]:
        row = db.query(models.AppSetting).filter(models.AppSetting.key == key).first()
        if row:
            row.value = val
        else:
            db.add(models.AppSetting(key=key, value=val))
    db.commit()
    return {"enabled": payload.enabled, "percent": payload.percent}


@router.put("/admin/settings/founding-50", response_model=schemas.Founding50Out)
def update_founding_50(
    payload: schemas.Founding50Update,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    claimed = get_founding_50_claimed(db)
    if payload.enabled and claimed >= payload.limit:
        raise HTTPException(
            status_code=400,
            detail=f"All {payload.limit} founding spots are already claimed. Increase the limit before re-enabling enrollment.",
        )
    for key, val in [
        (FOUNDING_50_ENABLED_KEY, "true" if payload.enabled else "false"),
        (FOUNDING_50_LIMIT_KEY, str(payload.limit)),
    ]:
        row = db.query(models.AppSetting).filter(models.AppSetting.key == key).first()
        if row:
            row.value = val
        else:
            db.add(models.AppSetting(key=key, value=val))
    db.commit()
    return schemas.Founding50Out(
        enabled=payload.enabled,
        limit=payload.limit,
        claimed=claimed,
    )
