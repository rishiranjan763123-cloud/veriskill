Create {{count}} role-based interview questions for a mock placement interview.

Role: {{role}}
Skills to cover: {{skills}}

Return ONLY a JSON array. Each item must be an object with:
"prompt" (the question), "topic" (short topic name), "rubric_hint" (what a good answer covers, one sentence).

Rules:
- Questions must test job skills only. Do not ask about age, gender, religion, caste, family, marital status or income.
- Mix conceptual, practical and trade-off questions suitable for a fresher.
