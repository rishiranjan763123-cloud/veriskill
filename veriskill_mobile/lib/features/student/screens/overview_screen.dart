import 'package:flutter/material.dart';
import '../../../shared/widgets/human_review_banner.dart';
import '../../../shared/widgets/error_state.dart';
import '../../../shared/widgets/loader.dart';
import '../../learning/screens/roadmap_screen.dart';
import '../providers/readiness_provider.dart';

class StudentOverview extends StatefulWidget {
  const StudentOverview({super.key});
  @override
  State<StudentOverview> createState() => _StudentOverviewState();
}

class _StudentOverviewState extends State<StudentOverview> {
  final provider = ReadinessProvider()..load();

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
          final data = provider.data;
          if (data == null) return const Loader();
          return ListView(padding: const EdgeInsets.all(16), children: [
            Text(data.role, style: Theme.of(context).textTheme.headlineSmall),
            Text('${data.coverage}% readiness (advisory)'),
            LinearProgressIndicator(value: data.coverage / 100),
            ListTile(title: const Text('Strong evidence'), subtitle: Text(data.strengths.join(', '))),
            ListTile(title: const Text('Build next'), subtitle: Text(data.gaps.join(', '))),
            FilledButton(
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const RoadmapScreen())),
              child: const Text('My learning path'),
            ),
            const HumanReviewBanner(),
          ]);
        },
      );
}
