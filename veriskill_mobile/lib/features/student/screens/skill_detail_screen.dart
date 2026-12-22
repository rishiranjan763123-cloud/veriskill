import 'package:flutter/material.dart';
import '../../../shared/widgets/status_badge.dart';
import '../data/skill_model.dart';

class SkillDetailScreen extends StatelessWidget {
  const SkillDetailScreen(this.skill, {super.key});
  final Skill skill;
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text(skill.name)),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          Align(alignment: Alignment.centerLeft, child: StatusBadge(skill.status)),
          ListTile(title: const Text('Evidence'), subtitle: Text(skill.evidence ?? 'Self-reported, no proof yet')),
        ]),
      );
}
