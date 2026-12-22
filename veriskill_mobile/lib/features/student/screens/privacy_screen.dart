import 'package:flutter/material.dart';
import '../../../core/router/app_router.dart';

class PrivacyScreen extends StatelessWidget {
  const PrivacyScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Privacy')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          const ListTile(title: Text('You'), subtitle: Text('Your profile, skills and evidence')),
          const ListTile(title: Text('Recruiters'), subtitle: Text('Only what you and your college approve')),
          FilledButton(onPressed: () => Navigator.pushNamed(context, Routes.consent), child: const Text('Change data sharing')),
        ]),
      );
}
