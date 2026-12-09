import 'package:flutter/material.dart';

import '../../theme.dart';
import '../constants/api_constants.dart';
import '../models/pay_by_qr.dart';
import '../models/reimbursement.dart' show pesoFromCentavos;

/// Shown when the pay-by-QR details could not be loaded at all. Mirrors the
/// server's own no-QR wording so the member is never left without a next step.
const kPayByQrUnavailableMessage =
    'Online payment is paused for now. Please contact MetroPaws to arrange '
    "payment, and our team will activate your pet's plan.";

const _centavosPerPeso = 100;
const _maxQrSide = 320.0;

/// How to pay for a plan while online payment is switched off: the exact
/// amount, the company QR codes, and what to send MetroPaws afterwards.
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

  const PayByQrSection({
    super.key,
    required this.amountPhp,
    required this.petName,
    required this.payByQr,
  });

  String get _who => petName.isEmpty ? 'your pet' : petName;

  @override
  Widget build(BuildContext context) {
    final methods = payByQr?.methods ?? const <PaymentQrMethod>[];
    final amount = amountPhp;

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
        _Step(
          number: 3,
          text:
              'Send MetroPaws the screenshot, the reference number, the '
              "email you sign in with and $_who's name. Email "
              '${ApiConstants.supportEmail}, or message us on Facebook or '
              'Viber.',
        ),
        _Step(
          number: 4,
          text:
              "We activate $_who's plan once the payment is confirmed in "
              'our account.',
        ),
      ],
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
