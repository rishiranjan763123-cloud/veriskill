import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class TokenStorage {
  static const _s = FlutterSecureStorage();
  static Future<void> save(String token, String role) async {
    await _s.write(key: 'token', value: token);
    await _s.write(key: 'role', value: role);
  }

  static Future<(String?, String?)> read() async => (await _s.read(key: 'token'), await _s.read(key: 'role'));
  static Future<void> clear() => _s.deleteAll();
}
