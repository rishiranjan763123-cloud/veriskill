class RoadmapStep {
  RoadmapStep.fromJson(Map<String, dynamic> j)
      : id = '${j['id']}',
        title = j['title'] as String,
        reason = j['reason'] as String,
        done = j['done'] as bool;
  final String id, title, reason;
  final bool done;
}
