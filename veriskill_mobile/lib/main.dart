import 'package:flutter/material.dart';
import 'app.dart';
import 'features/auth/providers/auth_provider.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await auth.restore();
  runApp(const VeriskillApp());
}
