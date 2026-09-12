import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:metropaws/features/member/bloc/member_bloc.dart';
import 'package:metropaws/features/member/screens/delete_account_screen.dart';
import 'package:metropaws/theme.dart';

/// Account deletion is the one irreversible action in the app, and it is there
/// because Apple requires it (Guideline 5.1.1(v)). The two things worth pinning
/// are the ones that stop a member ending their membership by accident: the
/// password gate, and the confirmation that follows it.
///
/// Nothing here lets the request reach the network — every case either fails
/// validation or cancels, so the bloc is never asked to do anything real.
Future<void> _pumpScreen(WidgetTester tester) async {
  tester.view.physicalSize = const Size(1080, 2400);
  tester.view.devicePixelRatio = 3.0;
  addTearDown(tester.view.reset);

  await tester.pumpWidget(
    MaterialApp(
      theme: buildLightTheme(),
      home: BlocProvider(
        create: (_) => MemberBloc(),
        child: const DeleteAccountScreen(),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('an empty password does not open the confirmation', (
    tester,
  ) async {
    await _pumpScreen(tester);

    await tester.tap(find.text('Delete my account'));
    await tester.pumpAndSettle();

    expect(find.text('Delete your account?'), findsNothing);
  });

  testWidgets('an empty password says so under the field', (tester) async {
    await _pumpScreen(tester);

    await tester.tap(find.text('Delete my account'));
    await tester.pumpAndSettle();

    expect(find.text('Enter your password to confirm'), findsOneWidget);
  });

  testWidgets('a password opens the confirmation dialog', (tester) async {
    await _pumpScreen(tester);

    await tester.enterText(find.byType(TextFormField), 'hunter2');
    await tester.tap(find.text('Delete my account'));
    await tester.pumpAndSettle();

    expect(find.text('Delete your account?'), findsOneWidget);
  });

  testWidgets('the confirmation warns that the benefit balance is forfeited', (
    tester,
  ) async {
    await _pumpScreen(tester);

    await tester.enterText(find.byType(TextFormField), 'hunter2');
    await tester.tap(find.text('Delete my account'));
    await tester.pumpAndSettle();

    // Scoped to the dialog: the same warning also sits in the consequence list
    // on the page behind it, so an unscoped finder matches twice.
    expect(
      find.descendant(
        of: find.byType(AlertDialog),
        matching: find.textContaining('remaining benefit balance is forfeited'),
      ),
      findsOneWidget,
    );
  });

  testWidgets('backing out of the confirmation leaves the screen open', (
    tester,
  ) async {
    await _pumpScreen(tester);

    await tester.enterText(find.byType(TextFormField), 'hunter2');
    await tester.tap(find.text('Delete my account'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Keep my account').last);
    await tester.pumpAndSettle();

    expect(find.text('Delete your account?'), findsNothing);
    expect(find.byType(DeleteAccountScreen), findsOneWidget);
  });

  testWidgets('the screen states that deletion is not a refund request', (
    tester,
  ) async {
    // Agreement §21: termination does not clear obligations, and there is no
    // refund path. A member must not read "delete" as "cancel and refund".
    await _pumpScreen(tester);

    expect(
      find.textContaining('not a refund request'),
      findsOneWidget,
    );
  });

  testWidgets('the screen states that financial records are kept', (
    tester,
  ) async {
    // The server anonymises rather than deletes, per Privacy Policy §5. Saying
    // so here is what keeps the app honest about what actually happens.
    await _pumpScreen(tester);

    expect(
      find.textContaining('Payment and claim records are kept'),
      findsOneWidget,
    );
  });
}
