import uuid

from sqlalchemy.orm import Session

from app.models.ai_log import AIRecommendationLog


def log_ai(
    db: Session, *, tenant_id: uuid.UUID, type: str, subject_id=None, actor_id=None, inputs_ref: dict | None = None,
    output: dict | None = None, model: str, prompt_version: str, status: str = "pending_review",
) -> AIRecommendationLog:
    """Every AI output is recorded with its inputs, model and prompt version (caller commits)."""
    row = AIRecommendationLog(
        tenant_id=tenant_id, type=type, subject_id=subject_id, actor_id=actor_id, inputs_ref=inputs_ref or {},
        output=output or {}, model=model, prompt_version=prompt_version, status=status,
    )
    db.add(row)
    return row
