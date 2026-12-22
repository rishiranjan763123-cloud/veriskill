import '../../../core/config/env.dart';
import '../../../core/network/api_client.dart';
import 'roadmap_model.dart';

class LearningApi {
  static final _demo = <Map<String, dynamic>>[
    {'id': '1', 'title': 'SQL joins practice', 'reason': 'From your mock drive report', 'done': false},
    {'id': '2', 'title': 'Build a small reporting API', 'reason': 'Creates new project evidence', 'done': false},
  ];

  static Future<List<RoadmapStep>> roadmap() async {
    final list = Env.demo ? _demo : await Api.get('/learning/roadmap') as List;
    return [for (final j in list) RoadmapStep.fromJson(Map<String, dynamic>.from(j as Map))];
  }

  static Future<void> complete(String id) async {
    if (Env.demo) {
      _demo.firstWhere((s) => s['id'] == id)['done'] = true;
      return;
    }
    await Api.post('/learning/tasks/$id/complete', {});
  }
}
