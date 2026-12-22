import 'package:flutter/material.dart';
import '../../../core/config/env.dart';
import '../data/evidence_model.dart';
import '../data/student_api.dart';

class AddEvidenceScreen extends StatefulWidget {
  const AddEvidenceScreen({super.key});
  @override
  State<AddEvidenceScreen> createState() => _AddEvidenceScreenState();
}

class _AddEvidenceScreenState extends State<AddEvidenceScreen> {
  final skill = TextEditingController(), title = TextEditingController(), link = TextEditingController();
  String message = '';

  @override
  void dispose() {
    skill.dispose();
    title.dispose();
    link.dispose();
    super.dispose();
  }

  Future<void> save() async {
    var result = Env.demo ? 'Demo only: nothing was saved.' : 'Sent for verification.';
    if (skill.text.trim().isEmpty || title.text.trim().isEmpty) {
      result = 'Enter a skill and a title.';
    } else {
      try {
        await StudentApi.addEvidence(Evidence(skill.text.trim(), title.text.trim(), link.text.trim()));
      } catch (e) {
        result = '$e';
      }
    }
    if (mounted) setState(() => message = result);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Add evidence')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          TextField(controller: skill, decoration: const InputDecoration(labelText: 'Skill')),
          TextField(controller: title, decoration: const InputDecoration(labelText: 'Project or certificate')),
          TextField(controller: link, decoration: const InputDecoration(labelText: 'Link (optional)')),
          const SizedBox(height: 16),
          FilledButton(onPressed: save, child: const Text('Save evidence')),
          Text(message),
        ]),
      );
}
