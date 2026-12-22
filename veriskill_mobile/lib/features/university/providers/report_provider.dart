import '../data/report_api.dart';

Future<List<Map<String, dynamic>>> loadUniversityReport() => ReportApi.colleges();
