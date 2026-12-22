import 'package:flutter/material.dart';
import '../../core/router/app_router.dart';
import '../../features/auth/providers/auth_provider.dart';

class RoleShell extends StatefulWidget {
  const RoleShell({super.key, required this.tabs});
  final List<(String, IconData, Widget)> tabs;
  @override
  State<RoleShell> createState() => _RoleShellState();
}

class _RoleShellState extends State<RoleShell> {
  int index = 0;
  Future<void> logout() async {
    await auth.logout();
    if (mounted) Navigator.pushNamedAndRemoveUntil(context, Routes.login, (_) => false);
  }

  @override
  Widget build(BuildContext context) {
    final tab = widget.tabs[index];
    return Scaffold(
      appBar: AppBar(title: Text(tab.$1), actions: [
        if (auth.user?.role == 'student')
          IconButton(tooltip: 'Data sharing', icon: const Icon(Icons.privacy_tip), onPressed: () => Navigator.pushNamed(context, Routes.consent)),
        IconButton(tooltip: 'Sign out', icon: const Icon(Icons.logout), onPressed: logout),
      ]),
      body: KeyedSubtree(key: ValueKey(index), child: tab.$3),
      bottomNavigationBar: widget.tabs.length < 2
          ? null
          : NavigationBar(
              selectedIndex: index,
              onDestinationSelected: (i) => setState(() => index = i),
              destinations: [for (final t in widget.tabs) NavigationDestination(icon: Icon(t.$2), label: t.$1)],
            ),
    );
  }
}
