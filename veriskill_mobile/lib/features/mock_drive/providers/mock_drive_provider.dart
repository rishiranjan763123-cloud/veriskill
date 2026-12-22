import 'package:flutter/foundation.dart';
import '../data/mock_drive_api.dart';
import '../data/report_model.dart';

class MockDriveProvider extends ChangeNotifier {
  List<MockReport>? reports;
  String? error;
  bool _disposed = false;

  Future<void> load() async {
    try {
      reports = await MockDriveApi.reports();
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
