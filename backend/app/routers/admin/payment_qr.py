"""Payment QR codes — the company GCash / GoTyme / UnionBank codes members scan
to pay for a plan while online payment is switched off.

Admins upload, replace, reorder and switch them off from the website's
Settings page. Members read the active ones through GET /settings/pay-by-qr.
"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app import auth as auth_utils
from app import models, schemas, storage
from app.database import get_db

router = APIRouter(tags=["admin"])

QR_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
QR_IMAGE_SUBDIR = "payment_qr"


def _required_text(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail=f"{field_name} is required.")
    return cleaned


def _find_method(db: Session, method_id: str) -> models.PaymentQrMethod:
    method = db.query(models.PaymentQrMethod).filter(models.PaymentQrMethod.id == method_id).first()
    if not method:
        raise HTTPException(status_code=404, detail="QR code not found")
    return method


def _next_sort_order(db: Session) -> int:
    last = db.query(models.PaymentQrMethod).order_by(models.PaymentQrMethod.sort_order.desc()).first()
    return last.sort_order + 1 if last else 0


@router.get("/payment-qr-methods", response_model=list[schemas.PaymentQrMethodOut])
def list_payment_qr_methods(
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.PaymentQrMethod)
        .order_by(models.PaymentQrMethod.sort_order, models.PaymentQrMethod.created_at)
        .all()
    )


@router.post("/payment-qr-methods", response_model=schemas.PaymentQrMethodOut, status_code=201)
def create_payment_qr_method(
    label: str = Form(...),
    account_name: str = Form(...),
    image: UploadFile = File(...),
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    method = models.PaymentQrMethod(
        label=_required_text(label, "Label"),
        account_name=_required_text(account_name, "Account name"),
        image_url=storage.save_upload(image, QR_IMAGE_SUBDIR, QR_IMAGE_TYPES),
        is_active=True,
        sort_order=_next_sort_order(db),
    )
    db.add(method)
    db.commit()
    db.refresh(method)
    return method


# Declared before /{method_id} so "order" is never read as an id.
@router.put("/payment-qr-methods/order", response_model=list[schemas.PaymentQrMethodOut])
def reorder_payment_qr_methods(
    payload: schemas.PaymentQrMethodOrderUpdate,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    methods = {m.id: m for m in db.query(models.PaymentQrMethod).all()}
    if sorted(payload.ids) != sorted(methods):
        raise HTTPException(status_code=422, detail="Send every QR code id exactly once.")
    for position, method_id in enumerate(payload.ids):
        methods[method_id].sort_order = position
    db.commit()
    return [methods[method_id] for method_id in payload.ids]


@router.put("/payment-qr-methods/{method_id}", response_model=schemas.PaymentQrMethodOut)
def update_payment_qr_method(
    method_id: str,
    label: str | None = Form(None),
    account_name: str | None = Form(None),
    is_active: bool | None = Form(None),
    image: UploadFile | None = File(None),
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    """Change any of the fields; a new image replaces the old file."""
    method = _find_method(db, method_id)
    if label is not None:
        method.label = _required_text(label, "Label")
    if account_name is not None:
        method.account_name = _required_text(account_name, "Account name")
    if is_active is not None:
        method.is_active = is_active
    replaced_url = None
    if image is not None:
        replaced_url = method.image_url
        method.image_url = storage.save_upload(image, QR_IMAGE_SUBDIR, QR_IMAGE_TYPES)
    db.commit()
    db.refresh(method)
    if replaced_url:
        storage.delete_upload(replaced_url)
    return method


@router.delete("/payment-qr-methods/{method_id}", status_code=204)
def delete_payment_qr_method(
    method_id: str,
    current_user: models.User = Depends(auth_utils.require_admin),
    db: Session = Depends(get_db),
):
    method = _find_method(db, method_id)
    image_url = method.image_url
    db.delete(method)
    db.commit()
    storage.delete_upload(image_url)
