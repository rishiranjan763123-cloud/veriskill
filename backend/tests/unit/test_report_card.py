from app.models.assessment import Question
from app.models.mock_drive import MockReport
from app.services import report_card_service
from app.services.assessment_service import grade
from app.utils.dates import utcnow


def q(topic, answer, marks=1):
    import uuid

    return Question(id=uuid.uuid4(), topic=topic, answer=answer, marks=marks, skill_id=None)


def test_grade_counts_marks_and_marks_lost_per_topic():
    a, b, c = q("SQL joins", "LEFT", 2), q("SQL joins", "CROSS", 2), q("APIs", "201", 1)
    score, mx, topics = grade([a, b, c], {str(a.id): "left", str(b.id): "wrong", str(c.id): "201"})
    assert (score, mx) == (3, 5)
    assert topics["SQL joins"]["marks_lost"] == 2 and topics["SQL joins"]["correct"] == 1
    assert topics["APIs"]["marks_lost"] == 0


def test_unanswered_questions_lose_marks():
    a = q("APIs", "201")
    assert grade([a], {})[0] == 0


def test_report_points_to_weakest_topic_and_compares_with_previous(db, world):
    base = dict(tenant_id=world["meridian"].id, student_id=world["rahul"].id, mock_drive_id=world["mock_drive"].id, status="completed", completed_at=utcnow())
    db.add(MockReport(retake_no=1, overall_pct=52.0, **base))
    second = MockReport(retake_no=2, overall_pct=62.0, weak_topics=[{"topic": "SQL joins", "marks_lost": 4}], **base)
    db.add(second)
    db.commit()
    rep = report_card_service.build_report(db, second)
    assert rep["comparison"] == {"previous_retake_no": 1, "previous_overall_pct": 52.0, "change_pts": 10.0}
    assert "SQL joins" in rep["next_step"] and "retake" in rep["next_step"]
