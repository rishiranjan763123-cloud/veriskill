import 'package:flutter/foundation.dart';
import '../../../core/network/api_client.dart';
import '../../../core/storage/token_storage.dart';
import '../data/auth_api.dart';
import '../data/user_model.dart';

final auth = AuthProvider();

class AuthProvider extends ChangeNotifier {
  User? user;

  Future<void> restore() async {
    try {
      final (token, role) = await TokenStorage.read();
      if (token != null && role != null) _set(token, role);
    } catch (_) {
      // Unreadable storage: start signed out
    }
  }

  Future<void> login(String email, String password) async {
    final r = await AuthApi.login(email, password);
    await start(r['access_token'] as String, r['role'] as String);
  }

  Future<void> start(String token, String role) async {
    await TokenStorage.save(token, role);
    _set(token, role);
  }

  Future<void> logout() async {
    await TokenStorage.clear();
    Api.token = null;
    user = null;
    notifyListeners();
  }

  void _set(String token, String role) {
    Api.token = token;
    user = User(role);
    notifyListeners();
  }
}
