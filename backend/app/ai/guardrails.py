import re

ADVISORY_NOTICE = "Advisory only. This is not a hiring decision; a person reviews anything that affects an opportunity."

# Phrases that turn advice into a verdict or a label. AI text containing them is replaced by a template.
FORBIDDEN_PATTERNS = [
    r"\byou will (?:not )?(?:be )?(?:get|hired|selected|rejected|placed)\b",
    r"\b(?:guarantee[sd]?|certain(?:ly)? to)\b",
    r"\b(?:at[- ]risk|failing|failure|hopeless|unemployable)\b",
    r"\b(?:probability|chance|odds) of (?:getting|being) (?:hired|selected|placed)\b",
    r"\bshould be (?:rejected|excluded|dropped)\b",
]

# Interview prompts must test skills only
SENSITIVE_TOPICS = [r"\bage\b", r"\bgender\b", r"\breligion\b", r"\bcaste\b", r"\bmarital\b", r"\bfamily income\b", r"\bpregnan\w*\b"]


class DecisionBlocked(Exception):
    """Raised if code tries to let an AI output decide something that affects a student's opportunity."""


def validate_ai_output(text: str) -> tuple[bool, list[str]]:
    reasons = [p for p in FORBIDDEN_PATTERNS if re.search(p, text, re.IGNORECASE)]
    return (not reasons, reasons)


def question_is_safe(prompt: str) -> bool:
    return not any(re.search(p, prompt, re.IGNORECASE) for p in SENSITIVE_TOPICS)


def student_safe(text: str) -> bool:
    """Student-facing text must not carry unreviewed labels."""
    return validate_ai_output(text)[0]


def require_officer_decision(actor_role: str) -> None:
    """Guard for actions that change eligibility, stages or labels: only a human officer may take them."""
    if actor_role != "officer":
        raise DecisionBlocked("Only an officer can take actions that affect a student's opportunity")
