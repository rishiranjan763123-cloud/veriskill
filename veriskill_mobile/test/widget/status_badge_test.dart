import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/material.dart';
import 'package:veriskill_mobile/shared/widgets/status_badge.dart';

void main() {
  testWidgets('shows the status', (t) async {
    await t.pumpWidget(const MaterialApp(home: Scaffold(body: StatusBadge('verified'))));
    expect(find.text('verified'), findsOneWidget);
  });
}
