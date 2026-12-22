import 'package:flutter/material.dart';
import '../../../core/config/env.dart';
import '../data/student_api.dart';

class ConnectGithubScreen extends StatefulWidget {
  const ConnectGithubScreen({super.key});
  @override
  State<ConnectGithubScreen> createState() => _ConnectGithubScreenState();
}

class _ConnectGithubScreenState extends State<ConnectGithubScreen> {
  String message = '';

  Future<void> connect() async {
    // The browser sign-in step needs the backend's OAuth URL
    var result = Env.demo ? 'Demo only: GitHub was not connected.' : 'Request sent.';
    try {
      await StudentApi.connectGithub();
    } catch (e) {
      result = '$e';
    }
    if (mounted) setState(() => message = result);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Connect GitHub')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          const Text('Access is read-only and you can remove it at any time.'),
          FilledButton(onPressed: connect, child: const Text('Connect GitHub')),
          Text(message),
        ]),
      );
}
