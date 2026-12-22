import 'package:flutter/material.dart';
import '../../../core/config/env.dart';
import '../data/recruiter_api.dart';

class FeedbackScreen extends StatefulWidget {
  const FeedbackScreen({super.key});
  @override
  State<FeedbackScreen> createState() => _FeedbackScreenState();
}

class _FeedbackScreenState extends State<FeedbackScreen> {
  final c0 = TextEditingController(), c1 = TextEditingController();
  String message = '';

  @override
  void dispose() {
    c0.dispose();
    c1.dispose();
    super.dispose();
  }

  Future<void> save() async {
    var result = Env.demo ? 'Saved for this demo session only.' : 'Feedback sent.';
    try {
      if (c0.text.trim().isEmpty || c1.text.trim().isEmpty) {
        result = 'Fill in both fields.';
      } else {
        await RecruiterApi.feedback(c0.text.trim(), c1.text.trim());
      }
    } catch (e) {
      result = '$e';
    }
    if (mounted) setState(() => message = result);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Feedback')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          TextField(controller: c0, maxLines: 1, decoration: const InputDecoration(labelText: 'Candidate name')),
          TextField(controller: c1, maxLines: 1, decoration: const InputDecoration(labelText: 'Interview note')),
          FilledButton(onPressed: save, child: const Text('Save')),
          Text(message),
        ]),
      );
}
