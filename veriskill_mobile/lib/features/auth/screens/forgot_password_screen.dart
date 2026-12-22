import 'package:flutter/material.dart';
import '../../../core/config/env.dart';
import '../data/auth_api.dart';

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key});
  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final email = TextEditingController();
  String message = '';

  @override
  void dispose() {
    email.dispose();
    super.dispose();
  }

  Future<void> submit() async {
    var result = Env.demo ? 'Demo only: no email was sent.' : 'If the account exists, a reset link was sent.';
    try {
      await AuthApi.forgot(email.text.trim());
    } catch (e) {
      result = '$e';
    }
    if (mounted) setState(() => message = result);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Reset password')),
        body: ListView(padding: const EdgeInsets.all(24), children: [
          TextField(controller: email, decoration: const InputDecoration(labelText: 'Email')),
          const SizedBox(height: 16),
          FilledButton(onPressed: submit, child: const Text('Send reset link')),
          Text(message),
        ]),
      );
}
