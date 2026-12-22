class Question {
  const Question(this.id, this.round, this.text, [this.options = const []]);
  Question.fromJson(Map<String, dynamic> j)
      : id = '${j['id']}',
        round = j['round'] as String,
        text = j['text'] as String,
        options = List<String>.from(j['options'] as List? ?? []);
  final String id, round, text;
  final List<String> options; // empty means a written answer
}
