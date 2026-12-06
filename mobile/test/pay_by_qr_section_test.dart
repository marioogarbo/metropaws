import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:metropaws/core/models/pay_by_qr.dart';
import 'package:metropaws/core/widgets/pay_by_qr_section.dart';
import 'package:metropaws/theme.dart';

/// While online payment is off, members pay by scanning a company QR code and
/// an admin activates the plan once the money arrives. The member moves the
/// money themselves, so the figure on screen has to be the server's quote and
/// nothing else, and a member with nothing to scan must still get a next step.
const _gcash = PaymentQrMethod(
  id: 'qr-1',
  label: 'GCash',
  accountName: 'MetroPaws Wellness Club',
  imageUrl: 'https://example.test/gcash.png',
);
const _goTyme = PaymentQrMethod(
  id: 'qr-2',
  label: 'GoTyme',
  accountName: 'MetroPaws Wellness Club',
  imageUrl: 'https://example.test/gotyme.png',
);
const _serverMessage = 'Please contact MetroPaws to arrange payment.';

PayByQr _payByQr(List<PaymentQrMethod> methods, {PaymentProof? proof}) =>
    PayByQr(
      paymentsEnabled: false,
      message: _serverMessage,
      methods: methods,
      proof: proof,
    );

PaymentProof _proof(String status, {String? reason}) => PaymentProof(
  id: 'proof-1',
  petId: 'pet-1',
  planId: 'plan-1',
  quotedAmountCentavos: 254900,
  status: status,
  referenceNumber: 'GC-123',
  rejectionReason: reason,
);

/// A real 1x1 PNG: the attached screenshot is drawn as a thumbnail.
final _screenshot = ProofScreenshot(
  bytes: Uint8List.fromList(const [
    137,
    80,
    78,
    71,
    13,
    10,
    26,
    10,
    0,
    0,
    0,
    13,
    73,
    72,
    68,
    82,
    0,
    0,
    0,
    1,
    0,
    0,
    0,
    1,
    8,
    6,
    0,
    0,
    0,
    31,
    21,
    196,
    137,
    0,
    0,
    0,
    13,
    73,
    68,
    65,
    84,
    120,
    218,
    99,
    100,
    248,
    207,
    80,
    15,
    0,
    3,
    134,
    1,
    128,
    90,
    52,
    125,
    107,
    0,
    0,
    0,
    0,
    73,
    69,
    78,
    68,
    174,
    66,
    96,
    130,
  ]),
  ext: 'png',
);

ProofStep _idleStep({
  ValueChanged<PaymentProofInput>? onSubmit,
  bool sending = false,
  String? error,
}) => ProofStep(
  sending: sending,
  error: error,
  onSubmit: onSubmit ?? (_) {},
  pickScreenshot: () async => _screenshot,
);

Future<void> _show(
  WidgetTester tester, {
  required int? amountPhp,
  required PayByQr? payByQr,
  ProofStep? proofStep,
}) async {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 3.0;
  addTearDown(tester.view.reset);

  await tester.pumpWidget(
    MaterialApp(
      theme: buildLightTheme(),
      home: Scaffold(
        body: SingleChildScrollView(
          child: PayByQrSection(
            amountPhp: amountPhp,
            petName: 'Mochi',
            payByQr: payByQr,
            proofStep: proofStep ?? _idleStep(),
          ),
        ),
      ),
    ),
  );
  // Not pumpAndSettle: a QR image's loading spinner never settles in a test.
  await tester.pump();
}

void main() {
  testWidgets('shows the exact quoted amount to pay', (tester) async {
    await _show(tester, amountPhp: 2549, payByQr: _payByQr([_gcash]));

    expect(find.text('₱2,549.00'), findsOneWidget);
  });

  testWidgets('says monthly instalments cannot be paid by QR', (tester) async {
    await _show(tester, amountPhp: 2549, payByQr: _payByQr([_gcash]));

    expect(
      find.textContaining("Monthly instalments can't be paid"),
      findsOneWidget,
    );
  });

  testWidgets('lists every QR code with its account name', (tester) async {
    await _show(tester, amountPhp: 2549, payByQr: _payByQr([_gcash, _goTyme]));

    expect(find.text('GCash'), findsOneWidget);
    expect(find.text('GoTyme'), findsOneWidget);
  });

  testWidgets('tapping a QR code opens it larger', (tester) async {
    await _show(tester, amountPhp: 2549, payByQr: _payByQr([_gcash]));

    final qr = find.bySemanticsLabel(RegExp('Enlarge the GCash QR code'));
    await tester.ensureVisible(qr);
    await tester.tap(qr);
    await tester.pump(const Duration(milliseconds: 300));

    expect(find.byType(Dialog), findsOneWidget);
  });

  testWidgets('says the plan waits for the payment to be confirmed', (
    tester,
  ) async {
    await _show(tester, amountPhp: 2549, payByQr: _payByQr([_gcash]));

    expect(
      find.textContaining('once the payment is confirmed'),
      findsOneWidget,
    );
  });

  group("the I've paid step", () {
    testWidgets('cannot send until there is a reference or a screenshot', (
      tester,
    ) async {
      await _show(tester, amountPhp: 2549, payByQr: _payByQr([_gcash]));

      final send = find.widgetWithText(ElevatedButton, 'Send proof of payment');
      await tester.ensureVisible(send);

      expect(tester.widget<ElevatedButton>(send).onPressed, isNull);
    });

    testWidgets('sends the reference number the member typed', (tester) async {
      PaymentProofInput? sent;
      await _show(
        tester,
        amountPhp: 2549,
        payByQr: _payByQr([_gcash]),
        proofStep: _idleStep(onSubmit: (input) => sent = input),
      );

      final field = find.byType(TextFormField);
      await tester.ensureVisible(field);
      await tester.enterText(field, 'GC-123');
      await tester.pump();
      await tester.tap(find.text('Send proof of payment'));
      await tester.pump();

      expect(sent?.referenceNumber, 'GC-123');
    });

    testWidgets('sends an attached screenshot', (tester) async {
      PaymentProofInput? sent;
      await _show(
        tester,
        amountPhp: 2549,
        payByQr: _payByQr([_gcash]),
        proofStep: _idleStep(onSubmit: (input) => sent = input),
      );

      final attach = find.text('Attach screenshot');
      await tester.ensureVisible(attach);
      await tester.tap(attach);
      await tester.pump();
      await tester.tap(find.text('Send proof of payment'));
      await tester.pump();

      expect(sent?.screenshot, same(_screenshot));
    });

    testWidgets('shows why the last send failed', (tester) async {
      await _show(
        tester,
        amountPhp: 2549,
        payByQr: _payByQr([_gcash]),
        proofStep: _idleStep(error: 'Network down.'),
      );

      expect(find.text('Network down.'), findsOneWidget);
    });

    testWidgets('cannot be sent twice while sending', (tester) async {
      await _show(
        tester,
        amountPhp: 2549,
        payByQr: _payByQr([_gcash]),
        proofStep: _idleStep(sending: true),
      );

      expect(find.text('Send proof of payment'), findsNothing);
    });
  });

  group('once proof of payment is sent', () {
    testWidgets('says the payment is waiting for confirmation', (tester) async {
      await _show(
        tester,
        amountPhp: 2549,
        payByQr: _payByQr([_gcash], proof: _proof('pending')),
      );

      expect(
        find.text('Payment sent, waiting for confirmation'),
        findsOneWidget,
      );
    });

    testWidgets('shows no QR code to pay a second time', (tester) async {
      await _show(
        tester,
        amountPhp: 2549,
        payByQr: _payByQr([_gcash], proof: _proof('pending')),
      );

      expect(find.text('GCash'), findsNothing);
    });

    testWidgets('states the amount that was sent', (tester) async {
      await _show(
        tester,
        amountPhp: 3000,
        payByQr: _payByQr([_gcash], proof: _proof('pending')),
      );

      expect(find.textContaining('₱2,549.00'), findsOneWidget);
    });
  });

  group('after a rejected proof', () {
    testWidgets('shows the reason', (tester) async {
      await _show(
        tester,
        amountPhp: 2549,
        payByQr: _payByQr([
          _gcash,
        ], proof: _proof('rejected', reason: 'Amount not received.')),
      );

      expect(find.textContaining('Amount not received.'), findsOneWidget);
    });

    testWidgets('shows the QR codes again', (tester) async {
      await _show(
        tester,
        amountPhp: 2549,
        payByQr: _payByQr([_gcash], proof: _proof('rejected')),
      );

      expect(find.text('GCash'), findsOneWidget);
    });
  });

  testWidgets('with no QR uploaded, shows the server message instead', (
    tester,
  ) async {
    await _show(tester, amountPhp: 2549, payByQr: _payByQr(const []));

    expect(find.text(_serverMessage), findsOneWidget);
  });

  testWidgets('when the QR details failed to load, still says who to contact', (
    tester,
  ) async {
    await _show(tester, amountPhp: 2549, payByQr: null);

    expect(find.text(kPayByQrUnavailableMessage), findsOneWidget);
  });

  testWidgets(
    'without a server quote, shows no QR code to pay a guessed amount',
    (tester) async {
      await _show(tester, amountPhp: null, payByQr: _payByQr([_gcash]));

      expect(find.text('GCash'), findsNothing);
    },
  );
}
