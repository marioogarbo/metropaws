import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:metropaws/core/models/pay_by_qr.dart';
import 'package:metropaws/core/models/pet.dart';
import 'package:metropaws/core/models/plan.dart';
import 'package:metropaws/core/models/plan_quote.dart';
import 'package:metropaws/core/widgets/agreement_checkbox.dart';
import 'package:metropaws/features/member/bloc/member_bloc.dart';
import 'package:metropaws/features/member/bloc/member_state.dart';
import 'package:metropaws/features/member/screens/plan_selection_screen.dart';
import 'package:metropaws/theme.dart';

/// The plan screen while online payment is off: each plan's button leads to
/// Pay by QR instead of PayMongo, and the sheet it opens has to lay out — it
/// is a scrolling list inside a draggable modal, where a layout mistake
/// renders a blank sheet that no static check catches.
final _pet = Pet(id: 'pet-1', name: 'mochi', createdAt: DateTime(2026, 1, 1));
const _plan = Plan(
  id: 'plan-1',
  name: 'Standard',
  subtitle: 'Standard',
  price: 2999,
  features: [],
  isFeatured: false,
  isActive: true,
  sortOrder: 0,
);
const _discountedQuote = PlanQuote(
  planId: 'plan-1',
  fullPhp: 2999,
  discountPhp: 450,
  finalPhp: 2549,
  discountPercent: 15,
);
const _gcash = PaymentQrMethod(
  id: 'qr-1',
  label: 'GCash',
  accountName: 'MetroPaws Wellness Club',
  imageUrl: 'https://example.test/gcash.png',
);

const _appLinksEvents = EventChannel('com.llfbandit.app_links/events');

const _pendingProof = PaymentProof(
  id: 'proof-1',
  petId: 'pet-1',
  planId: 'plan-1',
  quotedAmountCentavos: 254900,
  status: 'pending',
);

PlansLoaded _paymentsOff(
  List<PaymentQrMethod> methods, {
  PaymentProof? proof,
}) => PlansLoaded(
  plans: const [_plan],
  paymentsEnabled: false,
  quotes: const {'plan-1': _discountedQuote},
  payByQr: PayByQr(
    paymentsEnabled: false,
    message: 'Please contact MetroPaws to arrange payment.',
    methods: methods,
    proof: proof,
  ),
);

Future<MemberBloc> _showPlans(WidgetTester tester, PlansLoaded state) async {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 3.0;
  addTearDown(tester.view.reset);
  // The screen listens for the PayMongo return deep link; a test has no
  // platform side, so give the channel a silent one.
  tester.binding.defaultBinaryMessenger.setMockStreamHandler(
    _appLinksEvents,
    MockStreamHandler.inline(onListen: (_, _) {}),
  );

  final bloc = MemberBloc();
  addTearDown(bloc.close);
  await tester.pumpWidget(
    MaterialApp(
      theme: buildLightTheme(),
      home: BlocProvider.value(
        value: bloc,
        child: PlanSelectionScreen(pet: _pet),
      ),
    ),
  );
  // The screen's own plan fetch fails offline; wait for that before handing
  // it the state under test, so the failure cannot land on top of it.
  await tester.runAsync(
    () => Future<void>.delayed(const Duration(milliseconds: 200)),
  );
  await tester.pump();
  // ignore: invalid_use_of_visible_for_testing_member
  bloc.emit(state);
  await tester.pump();
  return bloc;
}

Future<void> _openSheetAndAgree(WidgetTester tester) async {
  await tester.tap(find.text('Pay by QR'));
  // One frame to start the sheet's entrance, then let it finish.
  await tester.pump();
  await tester.pump(const Duration(seconds: 1));
  await tester.tap(find.byType(Checkbox));
  await tester.pump();
}

void main() {
  testWidgets('a plan offers Pay by QR and no PayMongo badge', (tester) async {
    await _showPlans(tester, _paymentsOff(const [_gcash]));

    expect(find.text('Pay by QR'), findsOneWidget);
    expect(find.text('Secured by PayMongo'), findsNothing);
  });

  testWidgets(
    'the Pay by QR sheet shows the quoted amount once the agreement is ticked',
    (tester) async {
      await _showPlans(tester, _paymentsOff(const [_gcash]));

      await _openSheetAndAgree(tester);

      expect(tester.takeException(), isNull);
      expect(find.byType(AgreementCheckbox), findsOneWidget);
      expect(find.text('₱2,549.00'), findsOneWidget);
    },
  );

  testWidgets('with no QR uploaded, the plan cannot be picked', (tester) async {
    await _showPlans(tester, _paymentsOff(const []));

    expect(find.text('Unavailable'), findsOneWidget);
  });

  testWidgets('with proof already sent, the plan cannot be paid again', (
    tester,
  ) async {
    await _showPlans(
      tester,
      _paymentsOff(const [_gcash], proof: _pendingProof),
    );

    expect(find.text('Payment sent'), findsOneWidget);
    expect(find.text('Pay by QR'), findsNothing);
  });

  testWidgets('with proof already sent, the screen says it is waiting', (
    tester,
  ) async {
    await _showPlans(
      tester,
      _paymentsOff(const [_gcash], proof: _pendingProof),
    );

    expect(find.text('Payment sent, waiting for confirmation'), findsOneWidget);
  });

  testWidgets('sending proof from the sheet swaps the QR codes for waiting', (
    tester,
  ) async {
    final bloc = await _showPlans(tester, _paymentsOff(const [_gcash]));
    await _openSheetAndAgree(tester);

    // ignore: invalid_use_of_visible_for_testing_member
    bloc.emit(PaymentProofSent(_pendingProof));
    await tester.pump();

    expect(tester.takeException(), isNull);
    expect(find.text('GCash'), findsNothing);
    expect(find.text('Payment sent, waiting for confirmation'), findsWidgets);
  });

  testWidgets('a rejected proof is announced at the top of the plan list', (
    tester,
  ) async {
    const rejected = PaymentProof(
      id: 'proof-1',
      petId: 'pet-1',
      planId: 'plan-1',
      quotedAmountCentavos: 254900,
      status: 'rejected',
      rejectionReason: 'Amount not received.',
    );
    await _showPlans(tester, _paymentsOff(const [_gcash], proof: rejected));

    expect(find.text("We couldn't confirm your payment"), findsOneWidget);
    expect(find.text('Amount not received.'), findsOneWidget);
    expect(find.text('Pay by QR'), findsOneWidget);
  });
}
