from dataclasses import dataclass, field


@dataclass
class StudentContext:
    cgpa: float | None
    backlogs: int
    branch: str
    batch: int
    verified_skills: set[str] = field(default_factory=set)  # lower-case names
    skill_states: dict[str, str] = field(default_factory=dict)  # lower-case name -> state


def _fail(rule: dict, message: str, expected, actual) -> dict:
    return {"rule_id": rule["id"], "type": rule["type"], "message": message, "expected": expected, "actual": actual}


def evaluate(rules: list[dict], ctx: StudentContext) -> list[dict]:
    """Return the failed rules (empty list = passes). Every failure names the exact rule and the reason."""
    failed: list[dict] = []
    for rule in rules:
        rtype, value = rule["type"], rule["value"]
        if rtype == "min_cgpa":
            if ctx.cgpa is None or ctx.cgpa < value:
                actual = "not recorded" if ctx.cgpa is None else ctx.cgpa
                failed.append(_fail(rule, f"CGPA {actual} is below the required {value}", value, ctx.cgpa))
        elif rtype == "max_backlogs":
            if ctx.backlogs > value:
                failed.append(_fail(rule, f"Active backlogs ({ctx.backlogs}) exceed the maximum of {value}", value, ctx.backlogs))
        elif rtype == "branches":
            allowed = {b.lower() for b in value}
            if ctx.branch.lower() not in allowed:
                failed.append(_fail(rule, f"Branch {ctx.branch} is not in the eligible list ({', '.join(value)})", value, ctx.branch))
        elif rtype == "batch":
            if ctx.batch != value:
                failed.append(_fail(rule, f"Batch {ctx.batch} does not match the required batch {value}", value, ctx.batch))
        elif rtype == "required_skills":
            for name in value:
                key = name.lower()
                if key not in ctx.verified_skills:
                    state = ctx.skill_states.get(key, "not on profile")
                    failed.append(_fail(rule, f"Skill '{name}' is not verified (current status: {state})", name, state))
    return failed
