import 'package:flutter/material.dart';
import '../../../shared/widgets/api_view.dart';
import '../data/officer_api.dart';

class SupportQueueScreen extends StatelessWidget {
  const SupportQueueScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Support queue')),
        body: FutureList<Map<String, dynamic>>(
          load: () => OfficerApi.list('support-flags'),
          row: (x, _) => Card(child: ListTile(title: Text('${x['title']}'), subtitle: Text('${x['detail']}'))),
        ),
      );
}
