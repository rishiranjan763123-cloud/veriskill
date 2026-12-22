import 'package:flutter_test/flutter_test.dart';
import 'package:veriskill_mobile/features/drives/data/drive_model.dart';

void main() {
  test('keeps the failed rule', () {
    final d = Drive.fromJson({'id': 1, 'company': 'A', 'role': 'B', 'eligible': false, 'reason': 'Backlog'});
    expect(d.eligible, isFalse);
    expect(d.reason, 'Backlog');
  });
}
