import 'package:flutter/material.dart';
import '../../../shared/widgets/error_state.dart';
import '../../../shared/widgets/loader.dart';
import '../providers/drive_provider.dart';
import 'drive_detail_screen.dart';
import 'my_applications_screen.dart';

class DriveListScreen extends StatefulWidget {
  const DriveListScreen({super.key});
  @override
  State<DriveListScreen> createState() => _DriveListScreenState();
}

class _DriveListScreenState extends State<DriveListScreen> {
  final provider = DriveProvider()..load();

  @override
  void dispose() {
    provider.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: provider,
        builder: (context, _) {
          if (provider.error != null) return ErrorState(provider.error!);
          final items = provider.items;
          if (items == null) return const Loader();
          return ListView(padding: const EdgeInsets.all(16), children: [
            OutlinedButton(
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const MyApplicationsScreen())),
              child: const Text('My applications'),
            ),
            for (final d in items)
              Card(
                child: ListTile(
                  title: Text('${d.company}: ${d.role}'),
                  subtitle: Text(d.eligible ? 'Eligible' : 'Not eligible'),
                  onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => DriveDetailScreen(d))),
                ),
              ),
          ]);
        },
      );
}
