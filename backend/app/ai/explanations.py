import json
import uuid

from sqlalchemy.orm import Session

from app.ai.client import AIUnavailable, get_ai_client, load_prompt
from app.ai.guardrails import ADVISORY_NOTICE, validate_ai_output
from app.ai.logging import log_ai
from app.core.logging import get_logger

logger = get_logger("ai")
PROMPT_VERSION = "explanation_v1"
GAP_PROMPT_VERSION = "gap_summary_v1"


def _template_explanation(role: str, items: list[dict]) -> str:
    strong = [i["skill"] for i in items if i["label"] == "strong"]
    build = [i for i in items if i["label"] == "build"]
    parts = [f"For {role}, your evidence is strongest in {', '.join(strong) if strong else 'no skill yet'}."]
    for i in build[:3]:
        if i["evidence"]:
            e = i["evidence"][0]
            parts.append(f"{i['skill']}: latest evidence is {e['title']} from {e['source']} ({e['date'] or 'undated'}); {i['note']}")
        else:
            parts.append(f"{i['skill']}: there is no evidence yet, so it counts as a gap.")
    if build:
        parts.append(f"Next: practise {build[0]['skill']}, then add a small project or assessment so new evidence appears here.")
    return " ".join(parts)


def explain_coverage(db: Session, *, tenant_id: uuid.UUID, student_id: uuid.UUID, role_name: str, items: list[dict], actor_id=None) -> dict:
    fallback = _template_explanation(role_name, items)
    text, source, model = fallback, "template", "rule-based"
    compact = [{k: i[k] for k in ("skill", "state", "label", "evidence", "note")} for i in items]
    try:
        client = get_ai_client()
        raw = client.complete(
            "You explain placement-readiness evidence. Follow the rules in the user message exactly.",
            load_prompt(PROMPT_VERSION, role=role_name, items=json.dumps(compact, default=str)),
            max_tokens=400,
        )
        ok, _ = validate_ai_output(raw)
        if ok and raw:
            text, source, model = raw, "ai", client.model
    except AIUnavailable as exc:
        logger.info("AI unavailable, using template explanation: %s", exc)
    log_ai(db, tenant_id=tenant_id, type="explanation", subject_id=student_id, actor_id=actor_id,
           inputs_ref={"role": role_name, "skills": [i["skill"] for i in items]}, output={"text": text, "source": source},
           model=model, prompt_version=PROMPT_VERSION, status="info")
    return {"explanation": text, "source": source, "advisory": ADVISORY_NOTICE}


def summarize_cohort_gaps(db: Session, *, tenant_id: uuid.UUID, gaps: list[dict], actor_id=None) -> dict:
    top = ", ".join(f"{g['skill']} ({g['gap_pct']}%)" for g in gaps[:3]) or "no gaps recorded"
    text, source, model = f"Largest skill gaps in this cohort: {top}. Consider a practice workshop for the top gap and review support flags.", "template", "rule-based"
    try:
        client = get_ai_client()
        raw = client.complete("You summarise cohort skill gaps for a placement officer.",
                              load_prompt(GAP_PROMPT_VERSION, gaps=json.dumps(gaps[:8])), max_tokens=300)
        if raw and validate_ai_output(raw)[0]:
            text, source, model = raw, "ai", client.model
    except AIUnavailable:
        pass
    log_ai(db, tenant_id=tenant_id, type="gap_summary", actor_id=actor_id, inputs_ref={"gaps": len(gaps)},
           output={"text": text, "source": source}, model=model, prompt_version=GAP_PROMPT_VERSION, status="info")
    return {"summary": text, "source": source, "advisory": ADVISORY_NOTICE}
