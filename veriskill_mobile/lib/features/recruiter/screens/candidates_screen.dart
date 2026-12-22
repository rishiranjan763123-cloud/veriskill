import 'package:flutter/material.dart';
import '../../../shared/widgets/api_view.dart';
import '../providers/recruiter_provider.dart';
import '../data/candidate_model.dart';
import 'candidate_profile_screen.dart';

class CandidatesScreen extends StatelessWidget {
  const CandidatesScreen(this.roleId, {super.key});
  final String roleId;
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Candidates')),
        body: FutureList<Candidate>(
          load: () => recruiter.candidates(roleId),
          row: (c, _) => Card(
            child: ListTile(
              title: Text(c.name),
              subtitle: Text(c.program),
              onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => CandidateProfileScreen(c))),
            ),
          ),
        ),
      );
}
