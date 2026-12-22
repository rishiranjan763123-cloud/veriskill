import 'package:flutter_test/flutter_test.dart';
import 'package:veriskill_mobile/features/student/data/skill_model.dart';

void main() {
  test('reads skill status', () {
    expect(Skill.fromJson({'name': 'Java', 'status': 'expired'}).status, 'expired');
  });
}
