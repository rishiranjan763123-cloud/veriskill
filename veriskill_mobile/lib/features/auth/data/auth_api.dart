import '../../../core/network/api_client.dart';
import '../../../core/network/endpoints.dart';

class AuthApi {
  static Future<dynamic> login(String email, String password) =>
      Api.post(Endpoints.login, {'email': email, 'password': password});
  static Future<dynamic> register(Map<String, dynamic> body) => Api.post(Endpoints.register, body);
  static Future<dynamic> forgot(String email) => Api.post(Endpoints.forgot, {'email': email});
  static Future<dynamic> consent(bool share) => Api.post(Endpoints.consent, {'share_with_recruiters': share});
}
