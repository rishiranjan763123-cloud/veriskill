class Application {
  Application.fromJson(Map<String, dynamic> j)
      : title = j['title'] as String,
        status = j['status'] as String;
  final String title, status;
}
