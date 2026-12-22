class Candidate {
  Candidate.fromJson(Map<String, dynamic> j)
      : name = j['name'] as String,
        program = j['program'] as String,
        reasons = List<String>.from(j['reasons'] as List);
  final String name, program;
  final List<String> reasons;
}
