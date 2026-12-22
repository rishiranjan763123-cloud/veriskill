from app.core.errors import BadRequest

RULE_TYPES = {"min_cgpa", "max_backlogs", "branches", "batch", "required_skills"}


def validate_rules(rules: list[dict]) -> list[dict]:
    """Normalise and validate a rule list. Returns rules with stable ids."""
    if not isinstance(rules, list) or not rules:
        raise BadRequest("At least one eligibility rule is required")
    normalised, seen = [], set()
    for i, rule in enumerate(rules):
        rtype = rule.get("type")
        if rtype not in RULE_TYPES:
            raise BadRequest(f"Unknown rule type '{rtype}'", {"allowed": sorted(RULE_TYPES)})
        value = rule.get("value")
        if rtype in {"min_cgpa"} and not isinstance(value, (int, float)):
            raise BadRequest("min_cgpa needs a numeric value")
        if rtype in {"max_backlogs", "batch"} and not isinstance(value, int):
            raise BadRequest(f"{rtype} needs an integer value")
        if rtype in {"branches", "required_skills"} and (not isinstance(value, list) or not value):
            raise BadRequest(f"{rtype} needs a non-empty list")
        rid = rule.get("id") or f"{rtype}_{i + 1}"
        if rid in seen:
            raise BadRequest(f"Duplicate rule id '{rid}'")
        seen.add(rid)
        normalised.append({"id": rid, "type": rtype, "value": value})
    return normalised
