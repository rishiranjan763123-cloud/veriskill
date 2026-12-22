import 'package:flutter/material.dart';
import '../../features/auth/screens/consent_screen.dart';
import '../../features/auth/screens/forgot_password_screen.dart';
import '../../features/auth/screens/login_screen.dart';
import '../../features/auth/screens/register_screen.dart';
import 'role_guard.dart';

class Routes {
  static const login = 'login', register = 'register', forgot = 'forgot', consent = 'consent', home = 'home';
}

Route<dynamic> onGenerateRoute(RouteSettings s) => MaterialPageRoute(
      settings: s,
      builder: (_) => switch (s.name) {
        Routes.register => const RegisterScreen(),
        Routes.forgot => const ForgotPasswordScreen(),
        Routes.consent => const ConsentScreen(),
        Routes.home => const RoleGuard(),
        _ => const LoginScreen(),
      },
    );
