import 'package:flutter/material.dart';
import '../../core/network/api_client.dart';

class ApiView extends StatefulWidget {
  const ApiView({super.key, required this.path, required this.builder});
  final String path;
  final List<Widget> Function(dynamic data) builder;
  @override
  State<ApiView> createState() => _ApiViewState();
}

class _ApiViewState extends State<ApiView> {
  late final Future<dynamic> future = Api.get(widget.path);
  @override
  Widget build(BuildContext context) => FutureBuilder<dynamic>(
        future: future,
        builder: (context, s) {
          if (s.hasError) return Center(child: Text('${s.error}'));
          if (!s.hasData) return const Center(child: CircularProgressIndicator());
          return ListView(padding: const EdgeInsets.all(16), children: widget.builder(s.data));
        },
      );
}

Widget infoCard(String title, String subtitle) =>
    Card(child: ListTile(title: Text(title), subtitle: Text(subtitle)));

class FutureList<T> extends StatefulWidget {
  const FutureList({super.key, required this.load, required this.row});
  final Future<List<T>> Function() load;
  final Widget Function(T item, VoidCallback reload) row;
  @override
  State<FutureList<T>> createState() => _FutureListState<T>();
}

class _FutureListState<T> extends State<FutureList<T>> {
  late Future<List<T>> future = widget.load();
  void reload() {
    if (mounted) {
      setState(() {
        future = widget.load();
      });
    }
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<List<T>>(
        future: future,
        builder: (context, s) {
          if (s.hasError) return Center(child: Text('${s.error}'));
          if (!s.hasData) return const Center(child: CircularProgressIndicator());
          if (s.data!.isEmpty) return const Center(child: Text('Nothing here yet'));
          return ListView(padding: const EdgeInsets.all(16), children: [for (final x in s.data!) widget.row(x, reload)]);
        },
      );
}
