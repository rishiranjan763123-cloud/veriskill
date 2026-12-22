import 'package:flutter/material.dart';
import '../../../shared/widgets/empty_state.dart';
import '../../../shared/widgets/error_state.dart';
import '../../../shared/widgets/loader.dart';
import '../providers/mock_drive_provider.dart';
import 'assessment_runner_screen.dart';
import 'mock_report_screen.dart';

class MockDriveListScreen extends StatefulWidget {
  const MockDriveListScreen({super.key});
  @override
  State<MockDriveListScreen> createState() => _MockDriveListScreenState();
}

class _MockDriveListScreenState extends State<MockDriveListScreen> {
  final provider = MockDriveProvider()..load();

  @override
  void dispose() {
    provider.dispose();
    super.dispose();
  }

  Future<void> start() async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => const AssessmentRunnerScreen()));
    if (mounted) await provider.load();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: provider,
        builder: (context, _) {
          if (provider.error != null) return ErrorState(provider.error!);
          final reports = provider.reports;
          if (reports == null) return const Loader();
          return ListView(padding: const EdgeInsets.all(16), children: [
            FilledButton(onPressed: start, child: const Text('Start mock drive')),
            if (reports.isEmpty) const EmptyState('No attempts yet'),
            for (final r in reports)
              Card(
                child: ListTile(
                  title: Text('Attempt on ${r.date}'),
                  onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => MockReportScreen(r))),
                ),
              ),
          ]);
        },
      );
}
