class Skill {
  Skill.fromJson(Map<String, dynamic> j)
      : name = j['name'] as String,
        status = j['status'] as String,
        evidence = j['evidence'] as String?;
  final String name, status;
  final String? evidence;
}
