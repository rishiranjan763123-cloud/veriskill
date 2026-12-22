import '../../../core/config/env.dart';
import '../../../core/network/api_client.dart';
import 'appeal_model.dart';
import 'application_model.dart';
import 'drive_model.dart';

class DriveApi {
  static final _demoApplications = <Map<String, dynamic>>[];
  static const _demoDrives = <Map<String, dynamic>>[
    {'id': '1', 'company': 'Northstar Systems', 'role': 'Backend Engineer', 'eligible': true},
    {'id': '2', 'company': 'Coastal Labs', 'role': 'Data Analyst', 'eligible': false, 'reason': 'Needs a verified SQL assessment'},
  ];

  static Future<List<Drive>> drives() async {
    final list = Env.demo ? _demoDrives : await Api.get('/drives') as List;
    return [for (final j in list) Drive.fromJson(Map<String, dynamic>.from(j as Map))];
  }

  static Future<List<Application>> applications() async {
    final list = Env.demo ? _demoApplications : await Api.get('/applications/me') as List;
    return [for (final j in list) Application.fromJson(Map<String, dynamic>.from(j as Map))];
  }

  static Future<void> apply(Drive d) async {
    if (!Env.demo) {
      await Api.post('/drives/${d.id}/apply', {});
      return;
    }
    final title = '${d.company}: ${d.role}';
    if (!_demoApplications.any((a) => a['title'] == title)) {
      _demoApplications.add({'title': title, 'status': 'Applied'});
    }
  }

  static Future<void> appeal(Appeal a) async => Api.post('/appeals', a.toJson());
}
