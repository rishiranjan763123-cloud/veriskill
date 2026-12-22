import 'package:flutter/material.dart';
import '../../../core/config/env.dart';
import '../data/appeal_model.dart';
import '../data/drive_api.dart';

class AppealFormScreen extends StatefulWidget {
  const AppealFormScreen(this.driveId, {super.key});
  final String driveId;
  @override
  State<AppealFormScreen> createState() => _AppealFormScreenState();
}

class _AppealFormScreenState extends State<AppealFormScreen> {
  final text = TextEditingController();
  String message = '';

  @override
  void dispose() {
    text.dispose();
    super.dispose();
  }

  Future<void> send() async {
    var result = Env.demo ? 'Demo only: no appeal was sent.' : 'Appeal sent to your officer.';
    if (text.text.trim().isEmpty) {
      result = 'Explain why the decision should be reviewed.';
    } else {
      try {
        await DriveApi.appeal(Appeal(widget.driveId, text.text.trim()));
      } catch (e) {
        result = '$e';
      }
    }
    if (mounted) setState(() => message = result);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Appeal')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          TextField(controller: text, maxLines: 6, decoration: const InputDecoration(labelText: 'Your reason')),
          FilledButton(onPressed: send, child: const Text('Send appeal')),
          Text(message),
        ]),
      );
}
