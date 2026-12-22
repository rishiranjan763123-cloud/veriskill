class Env {
  static const demo = bool.fromEnvironment('DEMO', defaultValue: true);
  static const baseUrl = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');
}
