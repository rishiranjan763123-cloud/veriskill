import pytest

from app.ai.guardrails import (
    DecisionBlocked,
    question_is_safe,
    require_officer_decision,
    student_safe,
    validate_ai_output,
)


def test_verdicts_and_labels_are_rejected():
    for text in ("You will be hired soon.", "This student is at-risk.", "We guarantee a placement.", "Your probability of getting hired is high."):
        assert not validate_ai_output(text)[0], text


def test_plain_advice_passes():
    assert student_safe("Your SQL evidence is three months old. Practise joins and add a small project.")


def test_interview_questions_must_not_probe_protected_traits():
    assert not question_is_safe("What is your religion and marital status?")
    assert question_is_safe("Explain the difference between INNER and LEFT JOIN.")


def test_only_officers_can_take_decisions():
    require_officer_decision("officer")
    with pytest.raises(DecisionBlocked):
        require_officer_decision("student")
