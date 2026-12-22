import 'package:flutter/material.dart';
import 'connect_github_screen.dart';
import 'privacy_screen.dart';
import 'resume_screen.dart';
import '../../../shared/widgets/error_state.dart';
import '../../../shared/widgets/loader.dart';
import '../providers/profile_provider.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});
  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final provider = ProfileProvider()..load();

  @override
  void dispose() {
    provider.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: provider,
        builder: (context, _) {
          if (provider.error != null) return ErrorState(provider.error!);
          final data = provider.data;
          if (data == null) return const Loader();
          return ListView(padding: const EdgeInsets.all(16), children: [
            ListTile(title: Text('${data['name']}'), subtitle: Text('${data['program']}\n${data['email']}')),
            for (final (label, page) in <(String, Widget)>[
              ('Build my resume', const ResumeScreen()),
              ('Connect GitHub', const ConnectGithubScreen()),
              ('Privacy', const PrivacyScreen()),
            ])
              Card(
                child: ListTile(
                  title: Text(label),
                  onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => page)),
                ),
              ),
          ]);
        },
      );
}
