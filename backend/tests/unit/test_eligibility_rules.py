import pytest

from app.core.errors import BadRequest
from app.rules.eligibility_rules import StudentContext, evaluate
from app.rules.validators import validate_rules


def ctx(**kw):
    base = dict(cgpa=8.0, backlogs=0, branch="CSE", batch=2026, verified_skills={"python"}, skill_states={"python": "verified", "sql": "claimed"})
    return StudentContext(**{**base, **kw})


RULES = validate_rules([
    {"type": "min_cgpa", "value": 7.0}, {"type": "max_backlogs", "value": 0}, {"type": "branches", "value": ["CSE", "IT"]},
    {"type": "batch", "value": 2026}, {"type": "required_skills", "value": ["Python", "SQL"]},
])


def test_failed_rule_names_the_exact_reason():
    failed = evaluate(RULES, ctx())
    assert [f["type"] for f in failed] == ["required_skills"]
    assert "SQL" in failed[0]["message"] and "claimed" in failed[0]["message"]


def test_multiple_failures_are_all_reported():
    failed = evaluate(RULES, ctx(cgpa=6.2, backlogs=2, branch="ME", verified_skills={"python", "sql"}))
    assert {f["type"] for f in failed} == {"min_cgpa", "max_backlogs", "branches"}


def test_missing_cgpa_fails_min_cgpa():
    assert any(f["type"] == "min_cgpa" for f in evaluate(RULES, ctx(cgpa=None, verified_skills={"python", "sql"})))


def test_validator_rejects_bad_rules():
    for bad in ([], [{"type": "nope", "value": 1}], [{"type": "min_cgpa", "value": "high"}], [{"type": "branches", "value": []}]):
        with pytest.raises(BadRequest):
            validate_rules(bad)


def test_validator_assigns_stable_ids():
    assert [r["id"] for r in RULES] == ["min_cgpa_1", "max_backlogs_2", "branches_3", "batch_4", "required_skills_5"]
