import '../../../core/config/env.dart';
import '../../../core/network/api_client.dart';
import 'analytics_model.dart';

// Paths and fields are assumed; check openapi.json
class OfficerApi {
  static final _demo = <String, List<Map<String, dynamic>>>{
    'students': [{'title': 'Rahul Kumar', 'detail': 'B.Tech CSE'}],
    'appeals': [{'id': '1', 'title': 'Ananya M.', 'detail': 'SQL result is outdated'}],
    'support-flags': [{'title': 'SQL practice group', 'detail': 'Suggestion for officer review'}],
    'fairness': [{'title': 'Selection by branch', 'detail': 'Difference flagged for investigation'}],
    'reports': [{'title': 'Placement rate', 'detail': '68% (sample)'}],
    'audit': [{'title': 'Eligibility rule saved', 'detail': 'Version 3'}],
  };

  static Future<List<Map<String, dynamic>>> list(String kind) async {
    final data = Env.demo ? _demo[kind]! : await Api.get('/$kind') as List;
    return [for (final j in data) Map<String, dynamic>.from(j as Map)];
  }

  static Future<Analytics> analytics() async =>
      Analytics.fromJson(Map<String, dynamic>.from(await Api.get('/analytics/overview') as Map));

  static Future<void> importStudents(List<Map<String, String>> rows) async {
    if (Env.demo) {
      _demo['students']!.addAll([for (final r in rows) {'title': r['name'], 'detail': r['program']}]);
      return;
    }
    await Api.post('/students/import', {'students': rows});
  }

  static Future<void> createDrive(String company, String role) async =>
      Api.post('/drives', {'company': company, 'role': role});

  static Future<void> decide(String id, bool approve) async {
    if (Env.demo) {
      _demo['appeals']!.removeWhere((a) => a['id'] == id);
      return;
    }
    await Api.post('/appeals/$id/decision', {'approve': approve});
  }
}
