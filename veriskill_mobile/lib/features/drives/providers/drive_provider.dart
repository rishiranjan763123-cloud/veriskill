import 'package:flutter/foundation.dart';
import '../data/drive_api.dart';
import '../data/drive_model.dart';

class DriveProvider extends ChangeNotifier {
  List<Drive>? items;
  String? error;
  bool _disposed = false;

  Future<void> load() async {
    try {
      items = await DriveApi.drives();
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
