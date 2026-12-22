import 'package:flutter/material.dart';
import '../../../core/config/env.dart';
import '../../../core/router/app_router.dart';
import '../providers/auth_provider.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});
  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final email = TextEditingController(), password = TextEditingController();
  String error = '';
  bool busy = false;

  @override
  void dispose() {
    email.dispose();
    password.dispose();
    super.dispose();
  }

  Future<void> run(Future<void> Function() signIn) async {
    setState(() {
      busy = true;
      error = '';
    });
    try {
      await signIn();
      if (mounted) Navigator.pushReplacementNamed(context, Routes.home);
    } catch (e) {
      if (mounted) {
        setState(() {
          error = '$e';
          busy = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        body: SafeArea(
          child: ListView(padding: const EdgeInsets.all(24), children: [
            const SizedBox(height: 60),
            Image.asset('assets/images/logo.png', height: 64, alignment: Alignment.centerLeft),
            Text('Veriskill', style: Theme.of(context).textTheme.headlineLarge),
            const Text('Beyond claims. Backed by evidence.'),
            const SizedBox(height: 24),
            if (Env.demo)
              for (final role in ['student', 'officer', 'recruiter', 'university'])
                Padding(
                  padding: const EdgeInsets.only(top: 12),
                  child: FilledButton(onPressed: busy ? null : () => run(() => auth.start('demo', role)), child: Text('Demo as $role')),
                )
            else ...[
              TextField(controller: email, keyboardType: TextInputType.emailAddress, decoration: const InputDecoration(labelText: 'Email')),
              TextField(controller: password, obscureText: true, decoration: const InputDecoration(labelText: 'Password')),
              const SizedBox(height: 16),
              FilledButton(onPressed: busy ? null : () => run(() => auth.login(email.text.trim(), password.text)), child: const Text('Sign in')),
            ],
            TextButton(onPressed: () => Navigator.pushNamed(context, Routes.register), child: const Text('New student? Register')),
            TextButton(onPressed: () => Navigator.pushNamed(context, Routes.forgot), child: const Text('Forgot password?')),
            if (error.isNotEmpty) Text(error, style: const TextStyle(color: Colors.red)),
          ]),
        ),
      );
}
