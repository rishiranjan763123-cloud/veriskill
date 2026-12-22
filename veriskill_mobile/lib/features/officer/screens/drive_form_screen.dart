import 'package:flutter/material.dart';
import '../../../core/config/env.dart';
import '../data/officer_api.dart';

class DriveFormScreen extends StatefulWidget {
  const DriveFormScreen({super.key});
  @override
  State<DriveFormScreen> createState() => _DriveFormScreenState();
}

class _DriveFormScreenState extends State<DriveFormScreen> {
  final c0 = TextEditingController(), c1 = TextEditingController();
  String message = '';

  @override
  void dispose() {
    c0.dispose();
    c1.dispose();
    super.dispose();
  }

  Future<void> save() async {
    var result = Env.demo ? 'Saved for this demo session only.' : 'Drive created.';
    try {
      if (c0.text.trim().isEmpty || c1.text.trim().isEmpty) {
        result = 'Fill in both fields.';
      } else {
        await OfficerApi.createDrive(c0.text.trim(), c1.text.trim());
      }
    } catch (e) {
      result = '$e';
    }
    if (mounted) setState(() => message = result);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('New drive')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          TextField(controller: c0, maxLines: 1, decoration: const InputDecoration(labelText: 'Company')),
          TextField(controller: c1, maxLines: 1, decoration: const InputDecoration(labelText: 'Role')),
          FilledButton(onPressed: save, child: const Text('Save')),
          Text(message),
        ]),
      );
}
