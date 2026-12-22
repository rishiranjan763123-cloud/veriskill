import 'package:flutter/foundation.dart';
import '../data/learning_api.dart';
import '../data/roadmap_model.dart';

class LearningProvider extends ChangeNotifier {
  List<RoadmapStep>? items;
  String? error;
  bool _disposed = false;

  Future<void> load() async {
    try {
      items = await LearningApi.roadmap();
      error = null;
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
