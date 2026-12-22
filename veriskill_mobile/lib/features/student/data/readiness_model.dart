class Readiness {
  Readiness.fromJson(Map<String, dynamic> j)
      : role = j['role'] as String,
        coverage = (j['coverage'] as num).toInt(),
        strengths = List<String>.from(j['strengths'] as List),
        gaps = List<String>.from(j['gaps'] as List);
  final String role;
  final int coverage;
  final List<String> strengths, gaps;
}
