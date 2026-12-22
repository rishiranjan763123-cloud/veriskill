import 'package:flutter/foundation.dart';
import '../data/student_api.dart';


class ProfileProvider extends ChangeNotifier {
  Map<String, dynamic>? data;
  String? error;
  bool _disposed = false;

  Future<void> load() async {
    try {
      data = await StudentApi.profile();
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
