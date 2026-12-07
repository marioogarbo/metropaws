"""Proofs of payment members send after paying for a plan by QR.

An admin checks the money arrived in the company account, then confirms (the
plan is granted through the same path as any manual activation) or rejects
(the member sees the reason and the QR codes again).
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app import auth as auth_utils
from app import models, schemas
from app.database import get_db
from app.routers.payments import (
    CENTAVOS_PER_PESO,
    ManualCharge,
    record_manual_payment,
    require_eligible_quote,
)

router = APIRouter(tags=["admin"])

PROOF_NOTIFICATION_TYPE = "payment_proof"

PET_REMOVED_MESSAGE = (
    "The member has since removed this pet, so there is no plan to activate. "
    "Reject the proof and arrange a refund with the member."
)

NO_REFERENCE_MESSAGE = (
    "The member sent no reference number. Enter the reference from the "
    "company account so the payment can be traced."
)


def _find_pending_proof(db: Session, proof_id: str) -> models.PaymentProofSubmission:
    # Locked, so two admins clicking at once cannot both grant the plan.
    proof = (
        db.query(models.PaymentProofSubmission)
        .filter(models.PaymentProofSubmission.id == proof_id)
        .with_for_update()
        .first()
    )
    if not proof:
        raise HTTPException(status_code=404, detail="Proof of payment not found")
    if proof.status != models.PaymentProofStatus.pending:
        raise HTTPException(
            status_code=409, detail=f"This proof was already {proof.status.value}."
        )
    return proof


def _admin_view(proof: models.PaymentProofSubmission) -> schemas.AdminPaymentProofOut:
    member = proof.member
    return schemas.AdminPaymentProofOut(
        **schemas.PaymentProofOut.model_validate(proof).model_dump(),
        member_id=member.id,
        member_first_name=member.first_name,
        member_last_name=member.last_name,
        member_email=member.user.email if member.user else None,
        pet_name=proof.pet.name if proof.pet else None,
        plan_name=proof.plan.name,
    )


@router.get("/payment-proofs", response_model=list[schemas.AdminPaymentProofOut])
def list_payment_proofs(
    status: models.PaymentProofStatus = models.PaymentProofStatus.pending,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    """Proofs in one status, oldest first — the order they should be checked."""
    proofs = (
        db.query(models.PaymentProofSubmission)
        .options(
            joinedload(models.PaymentProofSubmission.member).joinedload(models.Member.user),
            joinedload(models.PaymentProofSubmission.pet),
            joinedload(models.PaymentProofSubmission.plan),
        )
        .filter(models.PaymentProofSubmission.status == status)
        .order_by(models.PaymentProofSubmission.created_at)
        .all()
    )
    return [_admin_view(proof) for proof in proofs]


@router.post("/payment-proofs/{proof_id}/confirm", response_model=schemas.PaymentOut)
def confirm_payment_proof(
    proof_id: str,
    payload: schemas.PaymentProofConfirmRequest,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    """The money arrived: record it and grant the plan.

    Records the amount the member was QUOTED, not today's price — they paid
    what the app showed them. Eligibility is still checked now, because the
    pet's plan may have changed since they paid.
    """
    proof = _find_pending_proof(db, proof_id)
    if proof.pet is None:
        raise HTTPException(status_code=409, detail=PET_REMOVED_MESSAGE)
    reference = (payload.payment_reference or "").strip() or proof.reference_number
    if not reference:
        raise HTTPException(status_code=422, detail=NO_REFERENCE_MESSAGE)
    require_eligible_quote(db, proof.pet, proof.plan_id)
    return record_manual_payment(
        db,
        proof.pet,
        ManualCharge(
            plan_id=proof.plan_id,
            amount_php=proof.quoted_amount_centavos // CENTAVOS_PER_PESO,
            discount_php=proof.quoted_discount_centavos // CENTAVOS_PER_PESO,
            reference=reference,
            admin_id=current_user.id,
        ),
    )


@router.post("/payment-proofs/{proof_id}/reject", response_model=schemas.PaymentProofOut)
def reject_payment_proof(
    proof_id: str,
    payload: schemas.PaymentProofRejectRequest,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    """The money did not arrive, or the proof does not match. The member sees
    the reason in the app, with the QR codes again."""
    reason = payload.reason.strip()
    if not reason:
        raise HTTPException(status_code=422, detail="Say why, so the member knows what to fix.")
    proof = _find_pending_proof(db, proof_id)
    proof.status = models.PaymentProofStatus.rejected
    proof.rejection_reason = reason
    proof.reviewed_by_user_id = current_user.id
    proof.reviewed_at = datetime.now(timezone.utc)
    db.add(_rejection_notification(proof))
    db.commit()
    db.refresh(proof)
    return proof


def _rejection_notification(proof: models.PaymentProofSubmission) -> models.Notification:
    """The member's bell: their payment was not confirmed, and why. Written in
    the same transaction as the rejection so one never exists without the other."""
    pet_name = proof.pet.name if proof.pet else "your pet"
    return models.Notification(
        member_id=proof.member_id,
        title="Payment not confirmed",
        body=(
            f"We couldn't confirm your QR payment for {pet_name}'s plan. "
            f"{proof.rejection_reason} Open the plan in the app to pay again "
            "or send new proof."
        ),
        type=PROOF_NOTIFICATION_TYPE,
        reference_id=proof.id,
    )
