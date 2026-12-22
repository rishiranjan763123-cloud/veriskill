import 'package:flutter/material.dart';
import '../../../shared/widgets/error_state.dart';
import '../../../shared/widgets/loader.dart';
import '../data/student_api.dart';

class ResumeScreen extends StatefulWidget {
  const ResumeScreen({super.key});
  @override
  State<ResumeScreen> createState() => _ResumeScreenState();
}

class _ResumeScreenState extends State<ResumeScreen> {
  late final Future<String> resume = build_();

  Future<String> build_() async {
    final p = await StudentApi.profile();
    final skills = await StudentApi.skills();
    final verified = skills.where((s) => s.status == 'verified').map((s) => '- ${s.name} (${s.evidence})').join('\n');
    return '${p['name']}\n${p['email']}\n${p['program']}\n\nVerified skills\n$verified';
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Resume preview')),
        body: FutureBuilder<String>(
          future: resume,
          builder: (context, s) {
            if (s.hasError) return ErrorState('${s.error}');
            if (!s.hasData) return const Loader();
            return Padding(padding: const EdgeInsets.all(16), child: SelectableText(s.data!));
          },
        ),
      );
}
