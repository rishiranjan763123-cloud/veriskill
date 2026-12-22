import 'package:flutter/foundation.dart';
import '../data/student_api.dart';
import '../data/skill_model.dart';

class SkillsProvider extends ChangeNotifier {
  List<Skill>? data;
  String? error;
  bool _disposed = false;

  Future<void> load() async {
    try {
      data = await StudentApi.skills();
    } catch (e) {
      error = '$e';
    }
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
