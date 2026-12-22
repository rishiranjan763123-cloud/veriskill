import 'package:flutter/material.dart';
import '../../features/auth/providers/auth_provider.dart';
import '../../features/auth/screens/login_screen.dart';
import '../../features/officer/screens/overview_screen.dart';
import '../../features/recruiter/screens/feedback_screen.dart';
import '../../features/recruiter/screens/roles_screen.dart';
import '../../features/recruiter/screens/schedule_screen.dart';
import '../../features/university/screens/university_reports_screen.dart';
import '../../features/drives/screens/drive_list_screen.dart';
import '../../features/mock_drive/screens/mock_drive_list_screen.dart';
import '../../features/student/screens/overview_screen.dart';
import '../../features/student/screens/profile_screen.dart';
import '../../features/student/screens/skills_screen.dart';
import '../../shared/widgets/role_shell.dart';

class RoleGuard extends StatelessWidget {
  const RoleGuard({super.key});
  @override
  Widget build(BuildContext context) => switch (auth.user?.role) {
        'student' => RoleShell(tabs: [
              ('Overview', Icons.home, const StudentOverview()),
              ('Skills', Icons.verified, const SkillsScreen()),
              ('Drives', Icons.work, const DriveListScreen()),
              ('Mock', Icons.quiz, const MockDriveListScreen()),
              ('Profile', Icons.person, const ProfileScreen()),
            ]),
        'officer' => const RoleShell(tabs: [('Overview', Icons.dashboard, OfficerOverview())]),
        'recruiter' => const RoleShell(tabs: [
            ('Roles', Icons.work, RolesScreen()),
            ('Schedule', Icons.event, ScheduleScreen()),
            ('Feedback', Icons.rate_review, FeedbackScreen()),
          ]),
        'university' => const RoleShell(tabs: [('Reports', Icons.bar_chart, UniversityReportsScreen())]),
        _ => const LoginScreen(),
      };
}
