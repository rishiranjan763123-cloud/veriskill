class Analytics {
  Analytics.fromJson(Map<String, dynamic> j)
      : students = (j['students'] as num).toInt(),
        coverage = (j['coverage'] as num).toInt(),
        offers = (j['offers'] as num).toInt();
  final int students, coverage, offers;
}
