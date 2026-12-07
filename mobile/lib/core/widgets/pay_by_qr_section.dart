import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../../theme.dart';
import '../constants/api_constants.dart';
import '../models/pay_by_qr.dart';
import '../models/reimbursement.dart' show pesoFromCentavos;
import '../services/api_service.dart';
import 'mp_button.dart';
import 'mp_text_field.dart';

/// Shown when the pay-by-QR details could not be loaded at all. Mirrors the
/// server's own no-QR wording so the member is never left without a next step.
const kPayByQrUnavailableMessage =
    'Online payment is paused for now. Please contact MetroPaws to arrange '
    "payment, and our team will activate your pet's plan.";

const _centavosPerPeso = 100;
const _maxQrSide = 320.0;
const _screenshotQuality = 85;
const _screenshotThumbSide = 64.0;
const _referenceMaxLength = 100;

/// Opens the phone's photo picker for the payment screenshot. Injected so a
/// widget test can hand one over without a platform channel.
typedef ScreenshotPicker = Future<ProofScreenshot?> Function();

Future<ProofScreenshot?> pickScreenshotFromGallery() async {
  final picked = await ImagePicker().pickImage(
    source: ImageSource.gallery,
    imageQuality: _screenshotQuality,
  );
  if (picked == null) return null;
  return ProofScreenshot(
    bytes: await picked.readAsBytes(),
    // picked.name, not .path — on web the path is a blob: URL with no real
    // extension.
    ext: picked.name.split('.').last.toLowerCase(),
  );
}

/// The "I've paid" step's link to whoever sends the proof: the plan screen
/// through MemberBloc, Add-a-Pet through ApiService directly, as each screen
/// already does for its own payments.
class ProofStep {
  final bool sending;

  /// Why the last send failed, shown under the form; null when it did not.
  final String? error;
  final ValueChanged<PaymentProofInput> onSubmit;
  final ScreenshotPicker pickScreenshot;

  const ProofStep({
    required this.sending,
    required this.onSubmit,
    this.error,
    this.pickScreenshot = pickScreenshotFromGallery,
  });
}

/// How to pay for a plan while online payment is switched off: the exact
/// amount, the company QR codes, and an "I've paid" step that sends MetroPaws
/// the proof. Once a proof is waiting ([PayByQr.proof] pending) a "payment
/// sent" card replaces all of it, so the member is never shown a code to pay
/// twice.
///
/// Plain data in, no BLoC and no network — both the plan screen and the
/// Add-a-Pet done step feed it, and the widget test drives it directly.
///
/// [amountPhp] is the SERVER quote's final price (Pack Discount included), in
/// whole pesos like every plan price. It is null when no quote could be
/// loaded, and then no QR code is shown at all: here the member moves the
/// money themselves, so the app must never fall back to a guessed figure the
/// way checkout can.
class PayByQrSection extends StatelessWidget {
  final int? amountPhp;
  final String petName;

  /// Null when `GET /settings/pay-by-qr` failed.
  final PayByQr? payByQr;
  final ProofStep proofStep;

  const PayByQrSection({
    super.key,
    required this.amountPhp,
    required this.petName,
    required this.payByQr,
    required this.proofStep,
  });

  String get _who => petName.isEmpty ? 'your pet' : petName;

  @override
  Widget build(BuildContext context) {
    final methods = payByQr?.methods ?? const <PaymentQrMethod>[];
    final amount = amountPhp;
    final proof = payByQr?.proof;

    if (proof != null && proof.isPending) {
      return PaymentProofWaiting(proof: proof, petName: petName);
    }
    if (methods.isEmpty) {
      return _Notice(text: payByQr?.message ?? kPayByQrUnavailableMessage);
    }
    if (amount == null) {
      return const _Notice(
        text:
            "We couldn't load the exact amount to pay. Go back and open "
            'the plan again, or contact MetroPaws at '
            '${ApiConstants.supportEmail}.',
      );
    }

    final amountLabel = pesoFromCentavos(amount * _centavosPerPeso);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (proof != null && proof.isRejected) ...[
          PaymentProofRejected(proof: proof),
          const SizedBox(height: 16),
        ],
        _AmountCard(amountLabel: amountLabel, petName: _who),
        const SizedBox(height: 24),
        _SectionLabel(
          methods.length == 1 ? 'Scan this QR code' : 'Scan any one of these',
        ),
        const SizedBox(height: 4),
        Text(
          'Tap a code to make it bigger. Paying from this phone? Save a '
          'screenshot of the code and upload it in your banking or e-wallet app.',
          style: Theme.of(context).textTheme.bodySmall?.copyWith(
            color: Theme.of(context).colorScheme.onSurfaceVariant,
          ),
        ),
        const SizedBox(height: 12),
        for (final method in methods) ...[
          _QrCard(method: method),
          const SizedBox(height: 16),
        ],
        const SizedBox(height: 8),
        const _SectionLabel('Then'),
        const SizedBox(height: 12),
        _Step(number: 1, text: 'Pay exactly $amountLabel.'),
        const _Step(
          number: 2,
          text: 'Take a screenshot of the payment confirmation.',
        ),
        const _Step(
          number: 3,
          text:
              'Send us the reference number or the screenshot below, so we '
              'know the payment is yours.',
        ),
        _Step(
          number: 4,
          text:
              "We activate $_who's plan once the payment is confirmed in "
              'our account.',
        ),
        const SizedBox(height: 12),
        _ProofForm(step: proofStep),
      ],
    );
  }
}

/// Shown in place of the QR codes while the pet's proof of payment is being
/// checked. Its whole job is to stop a second payment.
class PaymentProofWaiting extends StatelessWidget {
  final PaymentProof proof;
  final String petName;

  const PaymentProofWaiting({
    super.key,
    required this.proof,
    required this.petName,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    final who = petName.isEmpty ? 'your pet' : petName;
    final reference = proof.referenceNumber;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: cs.outline),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.hourglass_top_rounded,
                size: 20,
                color: AppColors.navy,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  'Payment sent, waiting for confirmation',
                  style: tt.titleMedium,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Text(
            "We're checking your payment of "
            '${pesoFromCentavos(proof.quotedAmountCentavos)} for $who. '
            "You don't need to pay again. We'll activate the plan as soon as "
            "it's confirmed in our account.",
            style: tt.bodyMedium?.copyWith(color: cs.onSurface),
          ),
          if (reference != null) ...[
            const SizedBox(height: 8),
            Text(
              'Reference: $reference',
              style: tt.bodySmall?.copyWith(color: cs.onSurfaceVariant),
            ),
          ],
          const SizedBox(height: 12),
          Text(
            'Questions? Email ${ApiConstants.supportEmail}, or message us on '
            'Facebook or Viber.',
            style: tt.bodySmall?.copyWith(color: cs.onSurfaceVariant),
          ),
        ],
      ),
    );
  }
}

/// The admin could not confirm the member's last proof of payment. Shown at
/// the top of the plan list and above the QR codes, so the member learns it
/// without having to open a plan first.
class PaymentProofRejected extends StatelessWidget {
  final PaymentProof proof;

  const PaymentProofRejected({super.key, required this.proof});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: cs.error),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.error_outline_rounded, size: 20, color: cs.error),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  "We couldn't confirm your payment",
                  style: tt.titleMedium,
                ),
                const SizedBox(height: 4),
                Text(
                  proof.rejectionReason ??
                      'Please contact MetroPaws at '
                          '${ApiConstants.supportEmail}.',
                  style: tt.bodyMedium?.copyWith(color: cs.onSurface),
                ),
                const SizedBox(height: 4),
                Text(
                  'Check the amount and reference, then pay or send new '
                  'proof below.',
                  style: tt.bodySmall?.copyWith(color: cs.onSurfaceVariant),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// The "I've paid" step: a reference number, a screenshot, or both. One of
/// the two is required — a proof with neither gives MetroPaws nothing to
/// look for.
class _ProofForm extends StatefulWidget {
  final ProofStep step;

  const _ProofForm({required this.step});

  @override
  State<_ProofForm> createState() => _ProofFormState();
}

class _ProofFormState extends State<_ProofForm> {
  final _reference = TextEditingController();
  ProofScreenshot? _screenshot;
  String? _pickError;

  @override
  void dispose() {
    _reference.dispose();
    super.dispose();
  }

  bool get _hasSomethingToSend =>
      _reference.text.trim().isNotEmpty || _screenshot != null;

  Future<void> _attach() async {
    final picked = await widget.step.pickScreenshot();
    if (picked == null || !mounted) return;
    if (picked.bytes.length > ApiService.maxUploadBytes) {
      setState(
        () => _pickError =
            'That image is over ${ApiService.maxUploadMb} MB. Please choose a '
            'smaller one.',
      );
      return;
    }
    setState(() {
      _screenshot = picked;
      _pickError = null;
    });
  }

  void _send() => widget.step.onSubmit(
    PaymentProofInput(
      referenceNumber: _reference.text,
      screenshot: _screenshot,
    ),
  );

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    final step = widget.step;
    final error = step.error ?? _pickError;
    final screenshot = _screenshot;

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: cs.outline),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const _SectionLabel("I've paid"),
          const SizedBox(height: 4),
          Text(
            'Enter the reference number from your payment confirmation, '
            'attach the screenshot, or both.',
            style: tt.bodySmall?.copyWith(color: cs.onSurfaceVariant),
          ),
          const SizedBox(height: 16),
          MpTextField(
            controller: _reference,
            label: 'Reference number',
            hint: 'e.g. 1023 456 789',
            maxLength: _referenceMaxLength,
            textInputAction: TextInputAction.done,
            onChanged: (_) => setState(() {}),
          ),
          const SizedBox(height: 4),
          if (screenshot == null)
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton.icon(
                onPressed: step.sending ? null : _attach,
                icon: const Icon(Icons.add_photo_alternate_outlined),
                label: const Text('Attach screenshot'),
              ),
            )
          else
            _AttachedScreenshot(
              screenshot: screenshot,
              onRemove: step.sending
                  ? null
                  : () => setState(() => _screenshot = null),
            ),
          if (error != null) ...[
            const SizedBox(height: 8),
            Text(error, style: tt.bodySmall?.copyWith(color: cs.error)),
          ],
          const SizedBox(height: 16),
          MpButton(
            label: 'Send proof of payment',
            loading: step.sending,
            onPressed: _hasSomethingToSend ? _send : null,
          ),
        ],
      ),
    );
  }
}

class _AttachedScreenshot extends StatelessWidget {
  final ProofScreenshot screenshot;
  final VoidCallback? onRemove;

  const _AttachedScreenshot({required this.screenshot, required this.onRemove});

  @override
  Widget build(BuildContext context) {
    final tt = Theme.of(context).textTheme;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: Image.memory(
              screenshot.bytes,
              width: _screenshotThumbSide,
              height: _screenshotThumbSide,
              fit: BoxFit.cover,
              semanticLabel: 'Attached payment screenshot',
              errorBuilder: (context, error, stack) => const SizedBox.square(
                dimension: _screenshotThumbSide,
                child: Icon(Icons.image_outlined, color: AppColors.navy),
              ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(child: Text('Screenshot attached', style: tt.bodyMedium)),
          TextButton(onPressed: onRemove, child: const Text('Remove')),
        ],
      ),
    );
  }
}

class _AmountCard extends StatelessWidget {
  final String amountLabel;
  final String petName;

  const _AmountCard({required this.amountLabel, required this.petName});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: cs.outline),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Amount to pay',
            style: tt.labelLarge?.copyWith(color: cs.onSurfaceVariant),
          ),
          const SizedBox(height: 4),
          // Gold is the member's money; goldDark is the contrast-safe gold on
          // a white card.
          Text(
            amountLabel,
            style: tt.displaySmall?.copyWith(
              color: AppColors.goldDark,
              fontWeight: FontWeight.w800,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            "One year of $petName's plan. Monthly instalments can't be paid "
            'by QR yet.',
            style: tt.bodySmall?.copyWith(color: cs.onSurfaceVariant),
          ),
        ],
      ),
    );
  }
}

class _QrCard extends StatelessWidget {
  final PaymentQrMethod method;

  const _QrCard({required this.method});

  void _enlarge(BuildContext context) {
    showDialog<void>(
      context: context,
      builder: (ctx) => Dialog(
        // White, not the receipt viewer's black: a scanner needs a light
        // quiet zone around the code.
        backgroundColor: AppColors.white,
        insetPadding: const EdgeInsets.all(12),
        child: Stack(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 48, 16, 16),
              child: InteractiveViewer(
                maxScale: 4,
                child: _QrImage(url: method.imageUrl, label: method.label),
              ),
            ),
            Positioned(
              top: 4,
              right: 4,
              child: IconButton(
                onPressed: () => Navigator.pop(ctx),
                icon: const Icon(Icons.close_rounded, color: AppColors.text),
                tooltip: 'Close',
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: cs.outline),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(method.label, style: tt.titleMedium),
          const SizedBox(height: 2),
          Text(
            method.accountName,
            style: tt.bodySmall?.copyWith(color: cs.onSurfaceVariant),
          ),
          const SizedBox(height: 12),
          Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: _maxQrSide),
              child: Semantics(
                button: true,
                label: 'Enlarge the ${method.label} QR code',
                child: InkWell(
                  onTap: () => _enlarge(context),
                  child: _QrImage(url: method.imageUrl, label: method.label),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _QrImage extends StatelessWidget {
  final String url;
  final String label;

  const _QrImage({required this.url, required this.label});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    return AspectRatio(
      aspectRatio: 1,
      child: Image.network(
        url,
        fit: BoxFit.contain,
        semanticLabel: '$label QR code',
        loadingBuilder: (context, child, progress) => progress == null
            ? child
            : const Center(
                child: CircularProgressIndicator(color: AppColors.navy),
              ),
        errorBuilder: (context, error, stack) => Center(
          child: Text(
            "Couldn't load this QR code. Check your connection and reopen "
            'this screen.',
            textAlign: TextAlign.center,
            style: tt.bodySmall?.copyWith(color: cs.onSurfaceVariant),
          ),
        ),
      ),
    );
  }
}

class _SectionLabel extends StatelessWidget {
  final String text;

  const _SectionLabel(this.text);

  @override
  Widget build(BuildContext context) =>
      Text(text, style: Theme.of(context).textTheme.titleMedium);
}

class _Step extends StatelessWidget {
  final int number;
  final String text;

  const _Step({required this.number, required this.text});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          CircleAvatar(
            radius: 12,
            backgroundColor: AppColors.navy,
            child: Text(
              '$number',
              style: tt.labelMedium?.copyWith(color: AppColors.white),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: SelectableText(
              text,
              style: tt.bodyMedium?.copyWith(color: cs.onSurface),
            ),
          ),
        ],
      ),
    );
  }
}

class _Notice extends StatelessWidget {
  final String text;

  const _Notice({required this.text});

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final tt = Theme.of(context).textTheme;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      decoration: BoxDecoration(
        color: cs.surfaceContainerHighest,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: cs.outline),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline_rounded, size: 18, color: cs.secondary),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              text,
              style: tt.bodyMedium?.copyWith(color: cs.onSurfaceVariant),
            ),
          ),
        ],
      ),
    );
  }
}
