"""Admin edits to a member's pets, and activating a plan paid for in person."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app import models, schemas, auth as auth_utils
from app.database import get_db
from app.domain import plan_term_utils
from app.routers.payments import apply_paid_payment, quote_active_plans

router = APIRouter(tags=["admin"])

def _find_member_pet(db: Session, member_id: str, pet_id: str) -> models.Pet:
    pet = (
        db.query(models.Pet)
        .filter(models.Pet.id == pet_id, models.Pet.member_id == member_id)
        .first()
    )
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    return pet


# --- Admin Pet Management ---

@router.put("/members/{member_id}/pets/{pet_id}", response_model=schemas.PetOut)
def update_pet_admin(
    member_id: str,
    pet_id: str,
    payload: schemas.PetUpdate,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    pet = (
        db.query(models.Pet)
        .options(joinedload(models.Pet.pet_services).joinedload(models.PetService.service_type))
        .filter(models.Pet.id == pet_id, models.Pet.member_id == member_id)
        .first()
    )
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(pet, field, value)
    db.commit()
    db.refresh(pet)
    return pet


@router.delete("/members/{member_id}/pets/{pet_id}", status_code=204)
def delete_pet_admin(
    member_id: str,
    pet_id: str,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    pet = db.query(models.Pet).filter(
        models.Pet.id == pet_id,
        models.Pet.member_id == member_id,
    ).first()
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    db.delete(pet)
    db.commit()


@router.get(
    "/members/{member_id}/pets/{pet_id}/plan-quotes",
    response_model=list[schemas.PlanQuoteOut],
)
def get_pet_plan_quotes_admin(
    member_id: str,
    pet_id: str,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    """What each plan costs this pet and whether it may be bought now — the
    same figures the member's checkout uses, so the admin collects the right
    amount before activating."""
    pet = _find_member_pet(db, member_id, pet_id)
    return quote_active_plans(db, pet.member, pet)


@router.post(
    "/members/{member_id}/pets/{pet_id}/activate-plan",
    response_model=schemas.PaymentOut,
    status_code=201,
)
def activate_pet_plan_admin(
    member_id: str,
    pet_id: str,
    payload: schemas.AdminActivatePlanRequest,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    """Activate an annual plan the member paid for outside the app.

    Records the payment (provider "manual", the server's price, the admin's
    reference) and grants exactly as an online payment would: same eligibility
    rules, same benefit replacement, same PawPoints. No receipt is emailed.
    """
    pet = _find_member_pet(db, member_id, pet_id)
    plan = (
        db.query(models.Plan)
        .filter(models.Plan.id == payload.plan_id, models.Plan.is_active == True)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found or inactive")

    quote = next(q for q in quote_active_plans(db, pet.member, pet) if q.plan_id == plan.id)
    if not quote.eligible:
        raise HTTPException(
            status_code=409, detail=plan_term_utils.eligibility_message(quote.eligibility)
        )

    payment = models.Payment(
        member_id=member_id,
        plan_id=plan.id,
        pet_id=pet.id,
        amount_php=quote.final_php,
        discount_php=quote.discount_php,
        provider=models.MANUAL_PAYMENT_PROVIDER,
        provider_payment_id=payload.payment_reference.strip(),
        status=models.PaymentStatus.pending,
    )
    db.add(payment)
    db.flush()
    apply_paid_payment(db, payment)
    db.refresh(payment)
    return payment
