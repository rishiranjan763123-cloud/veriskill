import '../../../core/config/env.dart';
import '../../../core/network/api_client.dart';
import 'question_model.dart';
import 'report_model.dart';

// Paths and fields are assumed. The backend should do the scoring.
class MockDriveApi {
  static final _demoReports = <Map<String, dynamic>>[];
  static const _demoQuestions = [
    Question('1', 'Aptitude', 'What is 15% of 200?', ['20', '30', '35']),
    Question('2', 'Coding', 'Write a function that reverses a string.'),
    Question('3', 'Interview', 'Explain the difference between a list and a set.'),
  ];

  static Future<List<Question>> questions() async {
    if (Env.demo) return _demoQuestions;
    return [for (final j in await Api.get('/mock-drives/questions') as List) Question.fromJson(Map<String, dynamic>.from(j as Map))];
  }

  static Future<List<MockReport>> reports() async {
    final list = Env.demo ? _demoReports : await Api.get('/mock-drives/reports') as List;
    return [for (final j in list) MockReport.fromJson(Map<String, dynamic>.from(j as Map))];
  }

  static Future<void> submit(Map<String, String> answers) async {
    if (!Env.demo) {
      await Api.post('/mock-drives/submit', {'answers': answers});
      return;
    }
    _demoReports.insert(0, {
      'date': DateTime.now().toString().substring(0, 16),
      'rounds': [
        {'name': 'Aptitude', 'score': answers['1'] == '30' ? 1 : 0, 'total': 1, 'note': 'Topic: percentages'},
        {'name': 'Coding', 'note': 'Demo: waiting for review'},
        {'name': 'Interview', 'note': 'Demo: waiting for review'},
      ],
    });
  }
}
