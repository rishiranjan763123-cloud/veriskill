import '../../../core/config/env.dart';
import '../../../core/network/api_client.dart';

class ReportApi {
  static Future<List<Map<String, dynamic>>> colleges() async {
    final list = Env.demo
        ? [{'college': 'Meridian Institute', 'placed': 68}, {'college': 'Coastal College', 'placed': 61}]
        : await Api.get('/reports/university') as List;
    return [for (final j in list) Map<String, dynamic>.from(j as Map)];
  }
}
