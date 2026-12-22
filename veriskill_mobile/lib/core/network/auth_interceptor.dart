import 'package:http/http.dart' as http;

class AuthClient extends http.BaseClient {
  AuthClient(this.token);
  final String? Function() token;
  final http.Client _inner = http.Client();

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) {
    request.headers['Content-Type'] = 'application/json';
    final t = token();
    if (t != null) request.headers['Authorization'] = 'Bearer $t';
    return _inner.send(request);
  }
}
