import 'package:flutter/material.dart';
import '../../../shared/widgets/api_view.dart';
import '../data/officer_api.dart';

class ReportsScreen extends StatelessWidget {
  const ReportsScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Reports')),
        body: FutureList<Map<String, dynamic>>(
          load: () => OfficerApi.list('reports'),
          row: (x, _) => Card(child: ListTile(title: Text('${x['title']}'), subtitle: Text('${x['detail']}'))),
        ),
      );
}
