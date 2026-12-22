import 'package:flutter/material.dart';
import '../data/auth_api.dart';

class ConsentScreen extends StatefulWidget {
  const ConsentScreen({super.key});
  @override
  State<ConsentScreen> createState() => _ConsentScreenState();
}

class _ConsentScreenState extends State<ConsentScreen> {
  bool share = false;
  String message = '';

  Future<void> save() async {
    var result = 'Choice saved.';
    try {
      await AuthApi.consent(share);
    } catch (e) {
      result = '$e';
    }
    if (mounted) setState(() => message = result);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Data sharing')),
        body: ListView(padding: const EdgeInsets.all(24), children: [
          SwitchListTile(title: const Text('Share my verified skills with approved recruiters'), value: share, onChanged: (v) => setState(() => share = v)),
          FilledButton(onPressed: save, child: const Text('Save choice')),
          Text(message),
        ]),
      );
}
