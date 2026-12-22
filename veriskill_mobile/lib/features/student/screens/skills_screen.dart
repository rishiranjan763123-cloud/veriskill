import 'package:flutter/material.dart';
import '../../../shared/widgets/empty_state.dart';
import '../../../shared/widgets/status_badge.dart';
import 'add_evidence_screen.dart';
import 'skill_detail_screen.dart';
import '../../../shared/widgets/error_state.dart';
import '../../../shared/widgets/loader.dart';
import '../providers/skills_provider.dart';

class SkillsScreen extends StatefulWidget {
  const SkillsScreen({super.key});
  @override
  State<SkillsScreen> createState() => _SkillsScreenState();
}

class _SkillsScreenState extends State<SkillsScreen> {
  final provider = SkillsProvider()..load();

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
            if (data.isEmpty) const EmptyState('No skills yet'),
            for (final s in data)
              Card(
                child: ListTile(
                  title: Text(s.name),
                  trailing: StatusBadge(s.status),
                  onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => SkillDetailScreen(s))),
                ),
              ),
            FilledButton(
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const AddEvidenceScreen())),
              child: const Text('Add evidence'),
            ),
          ]);
        },
      );
}
