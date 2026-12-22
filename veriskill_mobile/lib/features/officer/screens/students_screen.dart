import 'package:flutter/material.dart';
import '../../../shared/widgets/api_view.dart';
import '../data/officer_api.dart';

class StudentsScreen extends StatelessWidget {
  const StudentsScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Students')),
        body: FutureList<Map<String, dynamic>>(
          load: () => OfficerApi.list('students'),
          row: (x, _) => Card(child: ListTile(title: Text('${x['title']}'), subtitle: Text('${x['detail']}'))),
        ),
      );
}
