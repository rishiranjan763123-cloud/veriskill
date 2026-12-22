import 'package:flutter/material.dart';
import '../../../shared/widgets/error_state.dart';
import '../../../shared/widgets/loader.dart';
import '../data/mock_drive_api.dart';
import '../data/question_model.dart';

class AssessmentRunnerScreen extends StatefulWidget {
  const AssessmentRunnerScreen({super.key});
  @override
  State<AssessmentRunnerScreen> createState() => _AssessmentRunnerScreenState();
}

class _AssessmentRunnerScreenState extends State<AssessmentRunnerScreen> {
  final future = MockDriveApi.questions();
  final answers = <String, String>{};
  int index = 0;
  bool busy = false;
  String error = '';

  Future<void> submit() async {
    setState(() => busy = true);
    try {
      await MockDriveApi.submit(answers);
      if (mounted) Navigator.pop(context);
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
        appBar: AppBar(title: const Text('Mock drive')),
        body: FutureBuilder<List<Question>>(
          future: future,
          builder: (context, s) {
            if (s.hasError) return ErrorState('${s.error}');
            if (!s.hasData) return const Loader();
            if (s.data!.isEmpty) return const ErrorState('No questions available');
            final q = s.data![index];
            final last = index == s.data!.length - 1;
            return ListView(padding: const EdgeInsets.all(16), children: [
              Text('${q.round}: question ${index + 1} of ${s.data!.length}'),
              const SizedBox(height: 12),
              Text(q.text, style: Theme.of(context).textTheme.titleLarge),
              for (final o in q.options)
                ListTile(
                  title: Text(o),
                  leading: Icon(answers[q.id] == o ? Icons.radio_button_checked : Icons.radio_button_off),
                  onTap: () => setState(() => answers[q.id] = o),
                ),
              if (q.options.isEmpty)
                TextFormField(
                  key: ValueKey(q.id),
                  initialValue: answers[q.id],
                  maxLines: 8,
                  decoration: const InputDecoration(labelText: 'Your answer'),
                  onChanged: (v) => answers[q.id] = v,
                ),
              const SizedBox(height: 16),
              FilledButton(
                onPressed: busy ? null : (last ? submit : () => setState(() => index++)),
                child: Text(last ? 'Submit' : 'Next'),
              ),
              if (index > 0) TextButton(onPressed: () => setState(() => index--), child: const Text('Back')),
              Text(error),
            ]);
          },
        ),
      );
}
