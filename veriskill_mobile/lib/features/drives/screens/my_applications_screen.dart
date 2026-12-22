import 'package:flutter/material.dart';
import '../../../shared/widgets/error_state.dart';
import '../../../shared/widgets/loader.dart';
import '../../../shared/widgets/empty_state.dart';
import '../../../shared/widgets/status_badge.dart';
import '../providers/application_provider.dart';

class MyApplicationsScreen extends StatefulWidget {
  const MyApplicationsScreen({super.key});
  @override
  State<MyApplicationsScreen> createState() => _MyApplicationsScreenState();
}

class _MyApplicationsScreenState extends State<MyApplicationsScreen> {
  final provider = ApplicationProvider()..load();

  @override
  void dispose() {
    provider.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('My applications')),
        body: ListenableBuilder(
        listenable: provider,
        builder: (context, _) {
          if (provider.error != null) return ErrorState(provider.error!);
          final items = provider.items;
          if (items == null) return const Loader();
          return ListView(padding: const EdgeInsets.all(16), children: [
            if (items.isEmpty) const EmptyState('No applications yet'),
            for (final a in items) Card(child: ListTile(title: Text(a.title), trailing: StatusBadge(a.status))),
          ]);
        },
      ),
      );
}
