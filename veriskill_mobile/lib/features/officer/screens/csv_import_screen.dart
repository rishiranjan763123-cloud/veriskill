import 'package:flutter/material.dart';
import '../../../core/config/env.dart';
import '../data/officer_api.dart';

class CsvImportScreen extends StatefulWidget {
  const CsvImportScreen({super.key});
  @override
  State<CsvImportScreen> createState() => _CsvImportScreenState();
}

class _CsvImportScreenState extends State<CsvImportScreen> {
  final c0 = TextEditingController();
  String message = '';

  @override
  void dispose() {
    c0.dispose();
    super.dispose();
  }

  Future<void> save() async {
    var result = Env.demo ? 'Saved for this demo session only.' : 'Imported.';
    try {
      final rows = [
        for (final p in c0.text.split('\n').map((l) => l.split(',')))
          if (p.length == 3 && p[1].contains('@')) {'name': p[0].trim(), 'email': p[1].trim(), 'program': p[2].trim()}
      ];
      if (rows.isEmpty) {
        result = 'No valid rows found.';
      } else {
        await OfficerApi.importStudents(rows);
      }
    } catch (e) {
      result = '$e';
    }
    if (mounted) setState(() => message = result);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Import students')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          TextField(controller: c0, maxLines: 8, decoration: const InputDecoration(labelText: 'Paste rows: name,email,program')),
          FilledButton(onPressed: save, child: const Text('Save')),
          Text(message),
        ]),
      );
}
