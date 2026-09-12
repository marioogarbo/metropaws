from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.domain import rate_limit, wellness_scoring
from app import models, schemas, auth as auth_utils

public_router = APIRouter(tags=["wellness-checks"])
admin_router = APIRouter(prefix="/admin", tags=["admin"])

# 30 a minute per IP. Deliberately far looser than /auth/check-email: this form
# is promoted by a QR code at a public expo, and everyone in the booth queue can
# share one NAT'd address, so a tight limit would block visitors rather than bots.
_check_rate_limit = rate_limit.rate_limiter(limit=30, window_seconds=60)


def _result_payload(check: models.WellnessCheck) -> dict:
    """Rebuild the shown result from the row's own stored scores.

    Deriving the roadmap and the strong/strengthen split from `area_scores`
    rather than re-scoring `answers` keeps a replayed submission identical to
    the first one even if the rubric's point values change in between.
    """
    band, reading = wellness_scoring.band_for(check.total_score)
    strong, strengthen = wellness_scoring.split_areas(check.area_scores)
    return {
        "id": check.id,
        "total_score": check.total_score,
        "band": band,
        "band_reading": reading,
        "area_scores": check.area_scores,
        "strong_areas": strong,
        "areas_to_strengthen": strengthen,
        "roadmap": wellness_scoring.build_roadmap(check.area_scores),
    }


@public_router.post(
    "/wellness-checks",
    status_code=201,
    response_model=schemas.WellnessResultOut,
)
def submit_wellness_check(
    payload: schemas.WellnessCheckCreate,
    db: Session = Depends(get_db),
    _: None = Depends(_check_rate_limit),
):
    """Score a public wellness check and store it.

    The score is computed HERE and the client's own arithmetic is never read:
    the payload carries answer slugs, not points. The website still scores the
    same answers locally so the visitor sees a result with no network in the
    path, and compares the two.
    """
    if payload.client_submission_id:
        existing = (
            db.query(models.WellnessCheck)
            .filter(
                models.WellnessCheck.client_submission_id
                == payload.client_submission_id
            )
            .first()
        )
        # A POST that timed out after committing gets retried from the booth.
        # Replaying it must not write a second row.
        if existing:
            return _result_payload(existing)

    result = wellness_scoring.evaluate(payload.answers)
    check = models.WellnessCheck(
        **payload.model_dump(exclude={"answers"}),
        answers=payload.answers,
        area_scores=result.area_scores,
        total_score=result.total_score,
        band=result.band,
    )
    db.add(check)
    db.commit()
    db.refresh(check)
    return _result_payload(check)


@admin_router.get(
    "/wellness-checks",
    response_model=List[schemas.WellnessCheckOut],
)
def list_wellness_checks(
    source: Optional[str] = Query(None),
    band: Optional[str] = Query(None),
    consent_given: Optional[bool] = Query(None),
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    """Every check, newest first.

    Unpaginated, like founding reservations: the admin has no pagination
    anywhere, so a default limit would silently truncate a busy expo weekend
    and nothing on screen would say so.
    """
    print(
        f"[audit] admin={current_user.id} accessed wellness checks "
        f"(source={source}, band={band}, consent_given={consent_given})"
    )
    query = db.query(models.WellnessCheck)
    if source:
        query = query.filter(models.WellnessCheck.source == source)
    if band:
        query = query.filter(models.WellnessCheck.band == band)
    if consent_given is not None:
        query = query.filter(models.WellnessCheck.consent_given == consent_given)
    return query.order_by(models.WellnessCheck.created_at.desc()).all()


@admin_router.delete("/wellness-checks/{check_id}", status_code=204)
def delete_wellness_check(
    check_id: str,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    """Erase one check, for a visitor who asks and for our own test rows."""
    check = (
        db.query(models.WellnessCheck)
        .filter(models.WellnessCheck.id == check_id)
        .first()
    )
    if not check:
        raise HTTPException(status_code=404, detail="Wellness check not found")

    print(f"[audit] admin={current_user.id} deleted wellness check {check_id}")
    db.delete(check)
    db.commit()
