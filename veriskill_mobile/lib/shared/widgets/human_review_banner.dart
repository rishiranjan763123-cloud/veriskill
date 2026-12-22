import 'package:flutter/material.dart';

class HumanReviewBanner extends StatelessWidget {
  const HumanReviewBanner({super.key});
  @override
  Widget build(BuildContext context) => const Padding(
        padding: EdgeInsets.all(12),
        child: Text('AI suggestions are advisory. A person reviews important decisions.'),
      );
}
