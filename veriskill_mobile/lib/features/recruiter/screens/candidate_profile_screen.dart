import 'package:flutter/material.dart';
import '../../../shared/widgets/human_review_banner.dart';
import '../data/candidate_model.dart';

class CandidateProfileScreen extends StatelessWidget {
  const CandidateProfileScreen(this.candidate, {super.key});
  final Candidate candidate;
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text(candidate.name)),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          Text(candidate.program),
          for (final r in candidate.reasons) ListTile(leading: const Icon(Icons.check), title: Text(r)),
          const HumanReviewBanner(),
        ]),
      );
}
