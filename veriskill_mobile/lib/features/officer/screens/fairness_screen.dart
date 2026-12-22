import 'package:flutter/material.dart';
import '../../../shared/widgets/api_view.dart';
import '../data/officer_api.dart';

class FairnessScreen extends StatelessWidget {
  const FairnessScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Fairness review')),
        body: FutureList<Map<String, dynamic>>(
          load: () => OfficerApi.list('fairness'),
          row: (x, _) => Card(child: ListTile(title: Text('${x['title']}'), subtitle: Text('${x['detail']}'))),
        ),
      );
}
