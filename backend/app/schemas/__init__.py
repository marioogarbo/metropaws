"""Request and response shapes for the whole API.

This package replaced a single 1,000-line schemas.py. Every name is
re-exported here, so `import schemas` and `schemas.PetOut` work exactly as
they did — no caller needed changing.

Modules are layered so imports flow one way:

    validators -> services -> pets, plans -> members -> bookings -> clinics
    providers -> reimbursements

Keep it that way when adding a shape: if two modules need each other, the
shared piece belongs in the lower one.
"""
from app.schemas.validators import (
    validate_ph_phone,
)
from app.schemas.auth import (
    UserRole,
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from app.schemas.services import (
    ServiceTypeOut,
    MemberServiceOut,
    PetServiceOut,
    DeployServiceRequest,
    ServiceLogOut,
    AssignServiceRequest,
    ServiceLogBriefOut,
)
from app.schemas.plans import (
    SelectPlanRequest,
    PlanServiceOut,
    PlanServiceCapUpdate,
    PlanCreate,
    PlanUpdate,
    PlanOut,
)
from app.schemas.pets import (
    PetCreate,
    PetUpdate,
    PetOut,
    PetActivatePlanRequest,
    AdminActivatePlanRequest,
    PetWithHistoryOut,
)
from app.schemas.members import (
    MemberUpdate,
    AdminMemberUpdate,
    MemberOut,
    MemberDeleteRequest,
    MemberDirectPayUpdate,
    MemberSummary,
    MemberBriefOut,
    AdminMemberCreate,
)
from app.schemas.bookings import (
    ClinicBriefOut,
    BookingStatus,
    BookingCreate,
    BookingOut,
    AdminBookingOut,
    ClinicBookingOut,
)
from app.schemas.clinics import (
    ClinicPartnerCreate,
    ClinicPartnerUpdate,
    ClinicPartnerOut,
    ClinicScanResult,
)
from app.schemas.providers import (
    ReimbursementProviderCreate,
    ReimbursementProviderUpdate,
    ReimbursementProviderOut,
    ReimbursementProviderBriefOut,
)
from app.schemas.payments import (
    CheckoutRequest,
    InstallmentRequest,
    CheckoutResponse,
    PlanQuoteOut,
    PaymentOut,
    AdminPaymentOut,
)
from app.schemas.reimbursements import (
    ReimbursementEventOut,
    ReimbursementOut,
    ReimbursementPetOut,
    ReimbursementMemberOut,
    AdminReimbursementOut,
    ReimbursementReviewRequest,
    MarkPaidRequest,
    WalletPetOut,
    WalletOut,
)
from app.schemas.paw_points import (
    PawPointsBalanceOut,
    PawPointsTransactionOut,
    PawRewardOut,
    PawAwardRequest,
    PawRewardCreate,
    PawRewardUpdate,
    PawPointsMemberBalanceOut,
    PawPointsMemberDetailOut,
    PawRewardReachOut,
    PawPointsTopEarnerOut,
    PawPointsAdminSummaryOut,
)
from app.schemas.content import (
    FAQCreate,
    FAQUpdate,
    FAQOut,
    FAQReorderRequest,
    PromoCreate,
    PromoUpdate,
    PromoOut,
)
from app.schemas.directory import (
    DirectoryProviderCreate,
    DirectoryProviderUpdate,
    DirectoryProviderOut,
)
from app.schemas.reservations import (
    FoundingReservationCreate,
    FoundingReservationStatusUpdate,
    FoundingReservationOut,
)
from app.schemas.wellness import (
    WellnessCheckCreate,
    WellnessCheckOut,
    WellnessResultOut,
    WellnessRoadmapStepOut,
)
from app.schemas.settings import (
    AppSettingOut,
    PaymentsEnabledOut,
    PaymentsEnabledUpdate,
    Founding50Out,
    Founding50Update,
    FoundingStatusUpdate,
    MobileConfigOut,
    BookingEnabledUpdate,
    DirectProviderPaymentUpdate,
    PackDiscountOut,
    PackDiscountUpdate,
    PaymentQrMethodOut,
    PaymentQrMethodOrderUpdate,
    PayByQrOut,
)
from app.schemas.notifications import (
    NotificationOut,
)

__all__ = [
    "AdminBookingOut",
    "AdminMemberCreate",
    "AdminPaymentOut",
    "AdminReimbursementOut",
    "AppSettingOut",
    "PayByQrOut",
    "PaymentQrMethodOrderUpdate",
    "PaymentQrMethodOut",
    "AssignServiceRequest",
    "BookingCreate",
    "BookingEnabledUpdate",
    "BookingOut",
    "BookingStatus",
    "CheckoutRequest",
    "InstallmentRequest",
    "CheckoutResponse",
    "ClinicBookingOut",
    "ClinicBriefOut",
    "ClinicPartnerCreate",
    "ClinicPartnerOut",
    "ClinicPartnerUpdate",
    "ClinicScanResult",
    "DeployServiceRequest",
    "DirectProviderPaymentUpdate",
    "DirectoryProviderCreate",
    "DirectoryProviderOut",
    "DirectoryProviderUpdate",
    "FAQCreate",
    "FAQOut",
    "FAQReorderRequest",
    "FAQUpdate",
    "ForgotPasswordRequest",
    "Founding50Out",
    "Founding50Update",
    "FoundingReservationCreate",
    "FoundingReservationOut",
    "FoundingReservationStatusUpdate",
    "FoundingStatusUpdate",
    "LoginRequest",
    "MarkPaidRequest",
    "MemberBriefOut",
    "MemberDeleteRequest",
    "MemberDirectPayUpdate",
    "MemberOut",
    "MemberServiceOut",
    "MemberSummary",
    "MemberUpdate",
    "AdminMemberUpdate",
    "MobileConfigOut",
    "NotificationOut",
    "PackDiscountOut",
    "PackDiscountUpdate",
    "PawAwardRequest",
    "PawPointsAdminSummaryOut",
    "PawPointsBalanceOut",
    "PawPointsMemberBalanceOut",
    "PawPointsMemberDetailOut",
    "PawPointsTopEarnerOut",
    "PawPointsTransactionOut",
    "PawRewardCreate",
    "PawRewardOut",
    "PawRewardReachOut",
    "PawRewardUpdate",
    "PaymentOut",
    "PaymentsEnabledOut",
    "PaymentsEnabledUpdate",
    "PetActivatePlanRequest",
    "AdminActivatePlanRequest",
    "PetCreate",
    "PetOut",
    "PetServiceOut",
    "PetUpdate",
    "PetWithHistoryOut",
    "PlanCreate",
    "PlanOut",
    "PlanQuoteOut",
    "PlanServiceCapUpdate",
    "PlanServiceOut",
    "PlanUpdate",
    "PromoCreate",
    "PromoOut",
    "PromoUpdate",
    "RegisterRequest",
    "ReimbursementEventOut",
    "ReimbursementMemberOut",
    "ReimbursementOut",
    "ReimbursementPetOut",
    "ReimbursementProviderBriefOut",
    "ReimbursementProviderCreate",
    "ReimbursementProviderOut",
    "ReimbursementProviderUpdate",
    "ReimbursementReviewRequest",
    "ResetPasswordRequest",
    "SelectPlanRequest",
    "ServiceLogBriefOut",
    "ServiceLogOut",
    "ServiceTypeOut",
    "TokenResponse",
    "UserRole",
    "WalletOut",
    "WalletPetOut",
    "WellnessCheckCreate",
    "WellnessCheckOut",
    "WellnessResultOut",
    "WellnessRoadmapStepOut",
    "validate_ph_phone",
]
