import 'package:flutter/material.dart';
import '../../../shared/widgets/api_view.dart';
import '../providers/report_provider.dart';

class UniversityReportsScreen extends StatelessWidget {
  const UniversityReportsScreen({super.key});
  @override
  Widget build(BuildContext context) => FutureList<Map<String, dynamic>>(
        load: loadUniversityReport,
        row: (r, _) => Card(child: ListTile(title: Text('${r['college']}'), subtitle: Text('${r['placed']}% placed'))),
      );
}
