import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/material.dart';
import 'package:veriskill_mobile/features/auth/screens/login_screen.dart';

void main() {
  testWidgets('shows demo login', (t) async {
    await t.pumpWidget(const MaterialApp(home: LoginScreen()));
    expect(find.text('Demo as student'), findsOneWidget);
  });
}
