import '../../../core/network/api_client.dart';
import 'evidence_model.dart';
import 'readiness_model.dart';
import 'skill_model.dart';

class StudentApi {
  static Future<Map<String, dynamic>> profile() async => Map<String, dynamic>.from(await Api.get('/students/me') as Map);
  static Future<List<Skill>> skills() async =>
      [for (final j in await Api.get('/skills/me') as List) Skill.fromJson(Map<String, dynamic>.from(j as Map))];
  static Future<Readiness> readiness() async =>
      Readiness.fromJson(Map<String, dynamic>.from(await Api.get('/readiness/me') as Map));
  static Future<void> addEvidence(Evidence e) async => Api.post('/evidence', e.toJson());
  static Future<void> connectGithub() async => Api.post('/integrations/github/connect', {});
}
