import httpx

QUERY = """
query userStats($username: String!) {
  matchedUser(username: $username) {
    username
    submitStats { acSubmissionNum { difficulty count } }
  }
}
"""


def fetch_public_stats(username: str) -> dict | None:
    """Public solved-problem counts. A username alone does not prove ownership, so evidence built from this
    stays 'pending' until a mentor or officer confirms it."""
    try:
        r = httpx.post("https://leetcode.com/graphql", json={"query": QUERY, "variables": {"username": username}}, timeout=10)
        user = r.json().get("data", {}).get("matchedUser")
    except Exception:
        return None
    if not user:
        return None
    counts = {i["difficulty"].lower(): i["count"] for i in user["submitStats"]["acSubmissionNum"]}
    return {"username": user["username"], "solved_total": counts.get("all", 0),
            "easy": counts.get("easy", 0), "medium": counts.get("medium", 0), "hard": counts.get("hard", 0)}
