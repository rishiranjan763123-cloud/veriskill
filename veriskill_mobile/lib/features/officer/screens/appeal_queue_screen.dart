import 'package:flutter/material.dart';
import '../../../shared/widgets/api_view.dart';
import '../data/officer_api.dart';

class AppealQueueScreen extends StatelessWidget {
  const AppealQueueScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Appeals')),
        body: FutureList<Map<String, dynamic>>(
          load: () => OfficerApi.list('appeals'),
          row: (x, reload) => Card(
            child: ListTile(
              title: Text('${x['title']}'),
              subtitle: Text('${x['detail']}'),
              trailing: const Icon(Icons.gavel),
              onTap: () async {
                final approve = await showDialog<bool>(
                  context: context,
                  builder: (c) => AlertDialog(title: const Text('Decide this appeal'), actions: [
                    TextButton(onPressed: () => Navigator.pop(c), child: const Text('Cancel')),
                    TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Reject')),
                    TextButton(onPressed: () => Navigator.pop(c, true), child: const Text('Approve')),
                  ]),
                );
                if (approve == null) return;
                try {
                  await OfficerApi.decide('${x['id']}', approve);
                  reload();
                } catch (e) {
                  if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e')));
                }
              },
            ),
          ),
        ),
      );
}
