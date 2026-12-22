import 'package:flutter/material.dart';
import 'core/router/app_router.dart';
import 'core/theme/app_theme.dart';
import 'features/auth/providers/auth_provider.dart';

class VeriskillApp extends StatelessWidget {
  const VeriskillApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Veriskill',
        theme: appTheme,
        initialRoute: auth.user == null ? Routes.login : Routes.home,
        onGenerateRoute: onGenerateRoute,
      );
}
