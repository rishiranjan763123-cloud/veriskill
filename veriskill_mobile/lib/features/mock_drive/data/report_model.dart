class RoundResult {
  RoundResult.fromJson(Map<String, dynamic> j)
      : name = j['name'] as String,
        score = (j['score'] as num?)?.toInt(),
        total = (j['total'] as num?)?.toInt(),
        note = j['note'] as String;
  final String name, note;
  final int? score, total; // null until reviewed
}

class MockReport {
  MockReport.fromJson(Map<String, dynamic> j)
      : date = j['date'] as String,
        rounds = [for (final r in j['rounds'] as List) RoundResult.fromJson(Map<String, dynamic>.from(r as Map))];
  final String date;
  final List<RoundResult> rounds;
}
