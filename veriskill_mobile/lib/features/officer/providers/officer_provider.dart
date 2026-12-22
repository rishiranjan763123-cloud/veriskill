import 'package:flutter/foundation.dart';
import '../data/analytics_model.dart';
import '../data/officer_api.dart';

class OfficerProvider extends ChangeNotifier {
  Analytics? data;
  String? error;
  bool _disposed = false;

  Future<void> load() async {
    try {
      data = await OfficerApi.analytics();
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
