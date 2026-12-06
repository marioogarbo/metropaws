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

PayByQr _payByQr(List<PaymentQrMethod> methods) =>
    PayByQr(paymentsEnabled: false, message: _serverMessage, methods: methods);

Future<void> _show(
  WidgetTester tester, {
  required int? amountPhp,
  required PayByQr? payByQr,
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

  testWidgets(
    'tells the member what to send and that the plan waits for confirmation',
    (tester) async {
      await _show(tester, amountPhp: 2549, payByQr: _payByQr([_gcash]));

      expect(find.textContaining('the reference number'), findsOneWidget);
      expect(find.textContaining("Mochi's name"), findsOneWidget);
      expect(
        find.textContaining('once the payment is confirmed'),
        findsOneWidget,
      );
    },
  );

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
