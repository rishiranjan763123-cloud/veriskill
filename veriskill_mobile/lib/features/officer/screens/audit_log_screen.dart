import 'package:flutter/material.dart';
import '../../../shared/widgets/api_view.dart';
import '../data/officer_api.dart';

class AuditLogScreen extends StatelessWidget {
  const AuditLogScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Audit log')),
        body: FutureList<Map<String, dynamic>>(
          load: () => OfficerApi.list('audit'),
          row: (x, _) => Card(child: ListTile(title: Text('${x['title']}'), subtitle: Text('${x['detail']}'))),
        ),
      );
}
