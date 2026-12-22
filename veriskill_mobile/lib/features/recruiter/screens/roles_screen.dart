import 'package:flutter/material.dart';
import '../../../shared/widgets/api_view.dart';
import '../providers/recruiter_provider.dart';
import 'candidates_screen.dart';

class RolesScreen extends StatelessWidget {
  const RolesScreen({super.key});
  @override
  Widget build(BuildContext context) => FutureList<Map<String, dynamic>>(
        load: recruiter.roles,
        row: (r, _) => Card(
          child: ListTile(
            title: Text('${r['title']}'),
            onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => CandidatesScreen('${r['id']}'))),
          ),
        ),
      );
}
