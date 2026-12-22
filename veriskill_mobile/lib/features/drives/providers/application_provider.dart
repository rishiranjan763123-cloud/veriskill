import 'package:flutter/foundation.dart';
import '../data/drive_api.dart';
import '../data/application_model.dart';

class ApplicationProvider extends ChangeNotifier {
  List<Application>? items;
  String? error;
  bool _disposed = false;

  Future<void> load() async {
    try {
      items = await DriveApi.applications();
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
