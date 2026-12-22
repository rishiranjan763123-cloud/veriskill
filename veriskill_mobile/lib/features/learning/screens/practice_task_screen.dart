import 'package:flutter/material.dart';
import '../data/learning_api.dart';
import '../data/roadmap_model.dart';

class PracticeTaskScreen extends StatefulWidget {
  const PracticeTaskScreen(this.step, {super.key});
  final RoadmapStep step;
  @override
  State<PracticeTaskScreen> createState() => _PracticeTaskScreenState();
}

class _PracticeTaskScreenState extends State<PracticeTaskScreen> {
  String error = '';

  Future<void> done() async {
    try {
      await LearningApi.complete(widget.step.id);
      if (mounted) Navigator.pop(context);
    } catch (e) {
      if (mounted) setState(() => error = '$e');
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text(widget.step.title)),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          Text(widget.step.reason),
          const SizedBox(height: 16),
          FilledButton(onPressed: widget.step.done ? null : done, child: const Text('Mark as done')),
          Text(error),
        ]),
      );
}
