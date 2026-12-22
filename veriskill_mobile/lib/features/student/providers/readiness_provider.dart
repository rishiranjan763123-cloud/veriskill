import 'package:flutter/foundation.dart';
import '../data/student_api.dart';
import '../data/readiness_model.dart';

class ReadinessProvider extends ChangeNotifier {
  Readiness? data;
  String? error;
  bool _disposed = false;

  Future<void> load() async {
    try {
      data = await StudentApi.readiness();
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
