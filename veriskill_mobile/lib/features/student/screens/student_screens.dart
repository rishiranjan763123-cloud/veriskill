import 'package:flutter/material.dart';
import '../../../shared/widgets/api_view.dart';

final studentTabs = <(String, IconData, Widget)>[
  ('Overview', Icons.home, ApiView(path: '/readiness/me', builder: (d) => [
        infoCard(d['role'], '${d['coverage']}% readiness (advisory)'),
        infoCard('Strong evidence', (d['strengths'] as List).join(', ')),
        infoCard('Build next', (d['gaps'] as List).join(', ')),
      ])),
  ('Skills', Icons.verified, ApiView(path: '/skills/me', builder: (d) => [
        for (final s in d as List) infoCard(s['name'], '${s['status']}: ${s['evidence'] ?? 'Self-reported'}'),
      ])),
  ('Drives', Icons.work, ApiView(path: '/drives', builder: (d) => [
        for (final x in d as List)
          infoCard('${x['company']}: ${x['role']}', x['eligible'] ? 'Eligible' : 'Not eligible: ${x['reason']}'),
      ])),
];
