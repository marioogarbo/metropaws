"""App settings and feature flags, including the ones the mobile app reads at startup."""

from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.payments import PaymentProofOut


class AppSettingOut(BaseModel):
    key: str
    value: str

    model_config = {"from_attributes": True}


class PaymentsEnabledOut(BaseModel):
    payments_enabled: bool


class PaymentsEnabledUpdate(BaseModel):
    payments_enabled: bool

    model_config = {"from_attributes": True}


class Founding50Out(BaseModel):
    enabled: bool
    limit: int
    claimed: int


class Founding50Update(BaseModel):
    enabled: bool
    limit: int = 50


class FoundingStatusUpdate(BaseModel):
    is_founding: bool


class MobileConfigOut(BaseModel):
    booking_enabled: bool
    direct_provider_payment_enabled: bool = False


class BookingEnabledUpdate(BaseModel):
    booking_enabled: bool


class DirectProviderPaymentUpdate(BaseModel):
    direct_provider_payment_enabled: bool


class PackDiscountOut(BaseModel):
    enabled: bool
    percent: int


class PackDiscountUpdate(BaseModel):
    enabled: bool
    percent: int = Field(ge=0, le=100)


class PaymentQrMethodOut(BaseModel):
    """One company QR code a member scans to pay while online payment is off."""

    id: str
    label: str
    account_name: str
    image_url: str
    is_active: bool
    sort_order: int

    model_config = {"from_attributes": True}


class PaymentQrMethodOrderUpdate(BaseModel):
    """Every QR method id, in the order the app should show them."""

    ids: list[str] = Field(min_length=1)


class PayByQrOut(BaseModel):
    """What the app's Pay by QR section shows.

    `methods` holds the active QR codes, and is empty while online payment is
    on. `message` is the text to show when there is nothing to scan.
    `proof` is the asked-about pet's latest proof of payment while it is
    pending or rejected, so the app can show "waiting for confirmation"
    instead of the codes; null otherwise, and whenever no pet_id was given.
    """

    payments_enabled: bool
    message: str
    methods: list[PaymentQrMethodOut]
    proof: Optional[PaymentProofOut] = None
