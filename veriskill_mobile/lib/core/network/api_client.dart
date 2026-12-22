import 'dart:convert';
import 'package:http/http.dart' as http;
import '../config/env.dart';
import 'api_exception.dart';
import 'auth_interceptor.dart';

// API paths and fields are assumed; match them with openapi.json
class Api {
  static String? token;
  static const _limit = Duration(seconds: 15);

  static final _http = AuthClient(() => token);

  static Future<dynamic> get(String path) async {
    if (Env.demo) return _demo[path];
    return _decode(await _http.get(_uri(path)).timeout(_limit));
  }

  static Future<dynamic> post(String path, Map<String, dynamic> body) async {
    if (Env.demo) return <String, dynamic>{};
    return _decode(await _http.post(_uri(path), body: jsonEncode(body)).timeout(_limit));
  }

  static Uri _uri(String path) => Uri.parse('${Env.baseUrl}/api/v1$path');
  static dynamic _decode(http.Response r) {
    if (r.statusCode == 401) throw ApiException('Sign-in failed or session expired');
    if (r.statusCode >= 400) throw ApiException('Request failed (${r.statusCode})');
    return r.body.isEmpty ? null : jsonDecode(r.body);
  }

  static const _demo = <String, dynamic>{
    '/readiness/me': {'role': 'Backend Developer', 'coverage': 76, 'strengths': ['Python', 'APIs'], 'gaps': ['SQL joins']},
    '/skills/me': [
      {'name': 'Python', 'status': 'verified', 'evidence': 'GitHub project'},
      {'name': 'Cloud deployment', 'status': 'claimed', 'evidence': null},
      {'name': 'Java', 'status': 'expired', 'evidence': 'Lab project'},
    ],
    '/students/me': {'name': 'Rahul Kumar', 'email': 'rahul@example.com', 'program': 'B.Tech CSE'},
    '/drives': [
      {'company': 'Northstar Systems', 'role': 'Backend Engineer', 'eligible': true, 'reason': null},
      {'company': 'Coastal Labs', 'role': 'Data Analyst', 'eligible': false, 'reason': 'Needs a verified SQL assessment'},
    ],
    '/analytics/overview': {'students': 1248, 'coverage': 72, 'offers': 386},
    '/recruiter/candidates': [
      {'name': 'Rahul K.', 'program': 'B.Tech CSE', 'reasons': ['Python APIs: project and assessment', 'Debugging: limited evidence']},
    ],
  };
}
