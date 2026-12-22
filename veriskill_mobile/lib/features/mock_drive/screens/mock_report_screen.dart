import 'package:flutter/material.dart';
import '../../../shared/widgets/human_review_banner.dart';
import '../data/report_model.dart';

class MockReportScreen extends StatelessWidget {
  const MockReportScreen(this.report, {super.key});
  final MockReport report;
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Mock report')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          Text(report.date),
          for (final r in report.rounds)
            Card(
              child: ListTile(
                title: Text(r.name),
                subtitle: Text(r.note),
                trailing: Text(r.score == null ? 'Pending' : '${r.score}/${r.total}'),
              ),
            ),
          const HumanReviewBanner(),
        ]),
      );
}
