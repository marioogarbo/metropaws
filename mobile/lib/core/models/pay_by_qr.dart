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
/// for that case, shown verbatim.
class PayByQr {
  final bool paymentsEnabled;
  final String message;
  final List<PaymentQrMethod> methods;

  const PayByQr({
    required this.paymentsEnabled,
    required this.message,
    required this.methods,
  });

  factory PayByQr.fromJson(Map<String, dynamic> json) => PayByQr(
    paymentsEnabled: json['payments_enabled'] as bool,
    message: json['message'] as String,
    methods: (json['methods'] as List<dynamic>)
        .map((e) => PaymentQrMethod.fromJson(e as Map<String, dynamic>))
        .toList(),
  );
}
