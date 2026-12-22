import 'package:flutter/material.dart';
import '../providers/officer_provider.dart';
import 'students_screen.dart';
import 'csv_import_screen.dart';
import 'drive_form_screen.dart';
import 'appeal_queue_screen.dart';
import 'support_queue_screen.dart';
import 'fairness_screen.dart';
import 'reports_screen.dart';
import 'audit_log_screen.dart';

class OfficerOverview extends StatefulWidget {
  const OfficerOverview({super.key});
  @override
  State<OfficerOverview> createState() => _OfficerOverviewState();
}

class _OfficerOverviewState extends State<OfficerOverview> {
  final provider = OfficerProvider()..load();

  @override
  void dispose() {
    provider.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: provider,
        builder: (context, _) {
          final d = provider.data;
          return ListView(padding: const EdgeInsets.all(16), children: [
            if (provider.error != null) Text(provider.error!),
            if (d != null) Text('${d.students} students, ${d.coverage}% verified, ${d.offers} offers'),
            for (final (label, page) in <(String, Widget)>[
              ('Students', const StudentsScreen()),
              ('Import students', const CsvImportScreen()),
              ('New drive', const DriveFormScreen()),
              ('Appeals', const AppealQueueScreen()),
              ('Support queue', const SupportQueueScreen()),
              ('Fairness review', const FairnessScreen()),
              ('Reports', const ReportsScreen()),
              ('Audit log', const AuditLogScreen()),
            ])
              Card(child: ListTile(title: Text(label), onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => page)))),
          ]);
        },
      );
}
