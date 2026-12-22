import 'package:flutter/material.dart';
import '../../../core/config/env.dart';
import '../data/auth_api.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});
  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final fields = {for (final k in ['name', 'email', 'college_code', 'password']) k: TextEditingController()};
  String message = '';

  @override
  void dispose() {
    for (final c in fields.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> submit() async {
    var result = Env.demo ? 'Demo only: no account was created.' : 'Registered. Your officer may need to approve you.';
    if (fields.values.any((c) => c.text.trim().isEmpty)) {
      result = 'Fill in all fields.';
    } else {
      try {
        await AuthApi.register({for (final e in fields.entries) e.key: e.value.text.trim()});
      } catch (e) {
        result = '$e';
      }
    }
    if (mounted) setState(() => message = result);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Student registration')),
        body: ListView(padding: const EdgeInsets.all(24), children: [
          for (final e in fields.entries)
            TextField(controller: e.value, obscureText: e.key == 'password', decoration: InputDecoration(labelText: e.key.replaceAll('_', ' '))),
          const SizedBox(height: 16),
          FilledButton(onPressed: submit, child: const Text('Register')),
          Text(message),
        ]),
      );
}
