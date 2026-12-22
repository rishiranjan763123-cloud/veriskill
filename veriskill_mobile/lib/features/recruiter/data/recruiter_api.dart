import '../../../core/config/env.dart';
import '../../../core/network/api_client.dart';
import 'candidate_model.dart';

class RecruiterApi {
  static Future<List<Map<String, dynamic>>> roles() async {
    final list = Env.demo ? [{'id': '1', 'title': 'Backend Engineer'}] : await Api.get('/recruiter/roles') as List;
    return [for (final j in list) Map<String, dynamic>.from(j as Map)];
  }

  static Future<List<Candidate>> candidates(String roleId) async {
    final path = Env.demo ? '/recruiter/candidates' : '/recruiter/roles/$roleId/candidates';
    return [for (final j in await Api.get(path) as List) Candidate.fromJson(Map<String, dynamic>.from(j as Map))];
  }

  static Future<void> feedback(String candidate, String note) async =>
      Api.post('/recruiter/feedback', {'candidate': candidate, 'note': note});
}
