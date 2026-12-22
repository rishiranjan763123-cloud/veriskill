class Drive {
  Drive.fromJson(Map<String, dynamic> j)
      : id = '${j['id']}',
        company = j['company'] as String,
        role = j['role'] as String,
        eligible = j['eligible'] as bool,
        reason = j['reason'] as String?;
  final String id, company, role;
  final bool eligible;
  final String? reason;
}
