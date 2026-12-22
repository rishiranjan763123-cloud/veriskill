import 'package:flutter/material.dart';
import '../../../shared/widgets/error_state.dart';
import '../../../shared/widgets/loader.dart';
import '../providers/learning_provider.dart';
import 'practice_task_screen.dart';

class RoadmapScreen extends StatefulWidget {
  const RoadmapScreen({super.key});
  @override
  State<RoadmapScreen> createState() => _RoadmapScreenState();
}

class _RoadmapScreenState extends State<RoadmapScreen> {
  final provider = LearningProvider()..load();

  @override
  void dispose() {
    provider.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Learning path')),
        body: ListenableBuilder(
        listenable: provider,
        builder: (context, _) {
          if (provider.error != null) return ErrorState(provider.error!);
          final items = provider.items;
          if (items == null) return const Loader();
          return ListView(padding: const EdgeInsets.all(16), children: [
            for (final s in items)
              Card(
                child: ListTile(
                  leading: Icon(s.done ? Icons.check_circle : Icons.radio_button_off),
                  title: Text(s.title),
                  subtitle: Text(s.reason),
                  onTap: () async {
                    await Navigator.push(context, MaterialPageRoute(builder: (_) => PracticeTaskScreen(s)));
                    if (mounted) await provider.load();
                  },
                ),
              ),
          ]);
        },
      ),
      );
}
