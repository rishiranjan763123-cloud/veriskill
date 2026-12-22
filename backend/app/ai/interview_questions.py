import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.client import AIUnavailable, extract_json, get_ai_client, load_prompt
from app.ai.guardrails import question_is_safe
from app.ai.logging import log_ai
from app.core.logging import get_logger
from app.models.assessment import Question, QuestionBank

logger = get_logger("ai")
PROMPT_VERSION = "interview_questions_v1"

FALLBACK = [
    ("Explain the difference between an INNER JOIN and a LEFT JOIN with an example.", "SQL joins", "Defines both, shows row differences, mentions NULLs."),
    ("How would you design a REST endpoint to list orders with filtering and pagination?", "API design", "Resource naming, query params, status codes, pagination strategy."),
    ("You find a bug that only appears in production. Walk me through how you debug it.", "Debugging", "Reproduce, logs/metrics, isolate, fix, add a test."),
    ("When would you choose a relational database over a document store, and why?", "Database trade-offs", "Consistency, relationships, query needs, scale trade-offs."),
    ("Describe a project you built. What was your contribution and what would you change?", "Communication", "Clear structure, own contribution, honest reflection."),
]


def _get_bank(db: Session, tenant_id: uuid.UUID, actor_id) -> QuestionBank:
    bank = db.scalar(select(QuestionBank).where(QuestionBank.tenant_id == tenant_id, QuestionBank.type == "interview",
                                                QuestionBank.name == "Interview questions (AI-assisted)"))
    if not bank:
        bank = QuestionBank(tenant_id=tenant_id, name="Interview questions (AI-assisted)", type="interview", created_by=actor_id)
        db.add(bank)
        db.flush()
    return bank


def generate_interview_questions(db: Session, *, tenant_id: uuid.UUID, role: str, skills: list[str], count: int, actor_id=None) -> list[Question]:
    """Creates questions in 'pending_review'. An officer must approve them before any student sees them."""
    items, source, model = [], "template", "rule-based"
    try:
        client = get_ai_client()
        raw = client.complete("You write fair, skills-only interview questions.",
                              load_prompt(PROMPT_VERSION, count=count, role=role, skills=", ".join(skills)), max_tokens=1200, temperature=0.5)
        items = extract_json(raw)
        source, model = "ai", client.model
    except (AIUnavailable, ValueError) as exc:
        logger.info("Using template interview questions: %s", exc)
    if not items:
        items = [{"prompt": p, "topic": t, "rubric_hint": h} for p, t, h in FALLBACK][:count]

    bank = _get_bank(db, tenant_id, actor_id)
    created: list[Question] = []
    for it in items[:count]:
        prompt = str(it.get("prompt", "")).strip()
        if not prompt or not question_is_safe(prompt):
            continue
        q = Question(tenant_id=tenant_id, bank_id=bank.id, type="interview", prompt=prompt, topic=str(it.get("topic", "general"))[:120],
                     rubric_hint=it.get("rubric_hint"), status="pending_review", source=source, marks=5)
        db.add(q)
        created.append(q)
    db.flush()
    log_ai(db, tenant_id=tenant_id, type="interview_questions", actor_id=actor_id, inputs_ref={"role": role, "skills": skills},
           output={"question_ids": [str(q.id) for q in created], "source": source}, model=model, prompt_version=PROMPT_VERSION)
    return created
