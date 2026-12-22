import 'package:flutter/material.dart';
import '../data/drive_api.dart';
import '../data/drive_model.dart';
import 'appeal_form_screen.dart';

class DriveDetailScreen extends StatefulWidget {
  const DriveDetailScreen(this.drive, {super.key});
  final Drive drive;
  @override
  State<DriveDetailScreen> createState() => _DriveDetailScreenState();
}

class _DriveDetailScreenState extends State<DriveDetailScreen> {
  String message = '';

  Future<void> apply() async {
    var result = 'Applied.';
    try {
      await DriveApi.apply(widget.drive);
    } catch (e) {
      result = '$e';
    }
    if (mounted) setState(() => message = result);
  }

  @override
  Widget build(BuildContext context) {
    final d = widget.drive;
    return Scaffold(
      appBar: AppBar(title: Text(d.company)),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        Text(d.role, style: Theme.of(context).textTheme.headlineSmall),
        const SizedBox(height: 12),
        if (d.eligible)
          FilledButton(onPressed: message == 'Applied.' ? null : apply, child: const Text('Apply'))
        else ...[
          Text('Not eligible: ${d.reason ?? 'ask your officer'}'),
          OutlinedButton(
            onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => AppealFormScreen(d.id))),
            child: const Text('Appeal'),
          ),
        ],
        Text(message),
      ]),
    );
  }
}
