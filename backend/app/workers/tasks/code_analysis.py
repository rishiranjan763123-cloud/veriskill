"""Static analysis of repository *metadata only*. Student code is never executed or imported into the API process."""
from app.workers.celery_app import celery_app

TEST_HINTS = ("test/", "tests/", "__tests__/", "spec/", "_test.", ".test.", "test_")
CI_HINTS = (".github/workflows/", ".gitlab-ci.yml", "Jenkinsfile", ".circleci/")


def analyze_tree(paths: list[str]) -> dict:
    lower = [p.lower() for p in paths]
    return {
        "files": len(paths),
        "has_readme": any(p.split("/")[-1].startswith("readme") for p in lower),
        "has_tests": any(h in p for p in lower for h in TEST_HINTS),
        "has_ci": any(h.lower() in p for p in lower for h in CI_HINTS),
        "has_dockerfile": any(p.endswith("dockerfile") for p in lower),
    }


@celery_app.task(name="veriskill.code_analysis")
def analyze_repo(tenant_id: str, student_id: str, full_name: str, branch: str = "main") -> dict:
    from app.integrations.github_client import GithubClient

    return analyze_tree(GithubClient().tree_paths(full_name, branch))
