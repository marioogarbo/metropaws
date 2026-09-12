import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:metropaws/features/member/screens/member_dashboard_screen.dart'
    show navClearanceOf;

/// The floating nav capsule is drawn over the page (`extendBody: true`), so
/// every scrollable has to leave room for it by hand. That number used to be a
/// const 96 that counted no system inset at all, which put the last row of the
/// pet list, the claims list and the events list underneath the bar.
void main() {
  Future<double> clearanceWithInset(WidgetTester tester, double bottom) async {
    late double measured;
    await tester.pumpWidget(
      MediaQuery(
        data: MediaQueryData(padding: EdgeInsets.only(bottom: bottom)),
        child: Builder(
          builder: (context) {
            measured = navClearanceOf(context);
            return const SizedBox();
          },
        ),
      ),
    );
    return measured;
  }

  testWidgets('clears the bar on a device with no system inset', (tester) async {
    // bar 62 + lift 18 + fallback inset 12 + gap 10
    expect(await clearanceWithInset(tester, 0), 102);
  });

  testWidgets('clears the home indicator on an iPhone', (tester) async {
    // An iPhone with a home indicator reports 34pt. The old const 96 left the
    // last item 28pt underneath the capsule.
    expect(await clearanceWithInset(tester, 34), 124);
  });

  testWidgets('clears the taller Android 3-button bar', (tester) async {
    expect(await clearanceWithInset(tester, 48), 138);
  });

  testWidgets('grows with the inset rather than staying fixed', (tester) async {
    final noInset = await clearanceWithInset(tester, 0);
    final iphone = await clearanceWithInset(tester, 34);
    expect(iphone, greaterThan(noInset));
  });
}
