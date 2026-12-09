import 'dart:typed_data';

/// One company QR code (GCash, GoTyme, UnionBank, ...) a member scans to pay
/// for a plan while online payment is switched off. Admin-uploaded on the
/// website, so the app never bundles a QR image.
class PaymentQrMethod {
  final String id;
  final String label;
  final String accountName;
  final String imageUrl;

  const PaymentQrMethod({
    required this.id,
    required this.label,
    required this.accountName,
    required this.imageUrl,
  });

  factory PaymentQrMethod.fromJson(Map<String, dynamic> json) =>
      PaymentQrMethod(
        id: json['id'] as String,
        label: json['label'] as String,
        accountName: json['account_name'] as String,
        imageUrl: json['image_url'] as String,
      );
}

/// `GET /settings/pay-by-qr`. [methods] is empty while online payment is on,
/// or while no QR has been uploaded; [message] is the server's own wording
/// for that case, shown verbatim. [proof] is the asked-about pet's latest
/// proof of payment while it is pending or rejected; null otherwise.
class PayByQr {
  final bool paymentsEnabled;
  final String message;
  final List<PaymentQrMethod> methods;
  final PaymentProof? proof;

  const PayByQr({
    required this.paymentsEnabled,
    required this.message,
    required this.methods,
    this.proof,
  });

  bool get hasPendingProof => proof?.isPending ?? false;

  PayByQr withProof(PaymentProof proof) => PayByQr(
    paymentsEnabled: paymentsEnabled,
    message: message,
    methods: methods,
    proof: proof,
  );

  factory PayByQr.fromJson(Map<String, dynamic> json) {
    final proof = json['proof'];
    return PayByQr(
      paymentsEnabled: json['payments_enabled'] as bool,
      message: json['message'] as String,
      methods: (json['methods'] as List<dynamic>)
          .map((e) => PaymentQrMethod.fromJson(e as Map<String, dynamic>))
          .toList(),
      // Absent on a backend older than proofs of payment.
      proof: proof == null
          ? null
          : PaymentProof.fromJson(proof as Map<String, dynamic>),
    );
  }
}

/// A member's "I paid by QR" for one pet's plan (`PaymentProofOut`).
///
/// While [isPending] the app shows "waiting for confirmation" in place of the
/// QR codes, so the member does not pay twice. [quotedAmountCentavos] is the
/// server quote at the moment they sent it — what they were told to pay.
class PaymentProof {
  final String id;
  final String petId;
  final String planId;
  final int quotedAmountCentavos;
  final String? referenceNumber;
  final String? screenshotUrl;
  final String status;
  final String? rejectionReason;

  const PaymentProof({
    required this.id,
    required this.petId,
    required this.planId,
    required this.quotedAmountCentavos,
    required this.status,
    this.referenceNumber,
    this.screenshotUrl,
    this.rejectionReason,
  });

  bool get isPending => status == 'pending';
  bool get isRejected => status == 'rejected';

  factory PaymentProof.fromJson(Map<String, dynamic> json) => PaymentProof(
    id: json['id'] as String,
    petId: json['pet_id'] as String,
    planId: json['plan_id'] as String,
    quotedAmountCentavos: json['quoted_amount_centavos'] as int,
    status: json['status'] as String,
    referenceNumber: json['reference_number'] as String?,
    screenshotUrl: json['screenshot_url'] as String?,
    rejectionReason: json['rejection_reason'] as String?,
  );
}

/// A payment screenshot picked on the phone, ready to upload.
class ProofScreenshot {
  final Uint8List bytes;

  /// From the picked file's NAME, not its path (a blob URL on web).
  final String ext;

  const ProofScreenshot({required this.bytes, required this.ext});
}

/// What the member enters in the "I've paid" step. Both parts are optional:
/// the reference helps an admin find the money, the screenshot backs it up.
class PaymentProofInput {
  final String referenceNumber;
  final ProofScreenshot? screenshot;

  const PaymentProofInput({required this.referenceNumber, this.screenshot});
}
