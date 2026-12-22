from urllib.parse import urlencode

import httpx

from app.core.config import get_settings
from app.core.errors import BadRequest

API = "https://api.github.com"
SCOPE = "read:user"  # minimal: public profile and public repositories only


class GithubClient:
    def __init__(self, token: str | None = None):
        self.token = token
        self.http = httpx.Client(timeout=15, headers={"Accept": "application/vnd.github+json"})

    def _auth(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    @staticmethod
    def authorize_url(state: str) -> str:
        s = get_settings()
        if not s.github_client_id:
            raise BadRequest("GitHub integration is not configured")
        q = urlencode({"client_id": s.github_client_id, "redirect_uri": s.github_redirect_uri, "scope": SCOPE, "state": state})
        return f"https://github.com/login/oauth/authorize?{q}"

    def exchange_code(self, code: str) -> str:
        s = get_settings()
        r = self.http.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={"client_id": s.github_client_id, "client_secret": s.github_client_secret, "code": code,
                  "redirect_uri": s.github_redirect_uri},
        )
        token = r.json().get("access_token")
        if not token:
            raise BadRequest("GitHub did not return an access token")
        return token

    def get_user(self) -> dict:
        r = self.http.get(f"{API}/user", headers=self._auth())
        r.raise_for_status()
        return r.json()

    def list_repos(self, login: str, limit: int = 30) -> list[dict]:
        r = self.http.get(f"{API}/users/{login}/repos", params={"per_page": limit, "sort": "pushed", "type": "owner"}, headers=self._auth())
        r.raise_for_status()
        return r.json()

    def languages(self, full_name: str) -> dict[str, int]:
        r = self.http.get(f"{API}/repos/{full_name}/languages", headers=self._auth())
        return r.json() if r.status_code == 200 else {}

    def own_commit_count(self, full_name: str, login: str) -> int:
        r = self.http.get(f"{API}/repos/{full_name}/commits", params={"author": login, "per_page": 100}, headers=self._auth())
        return len(r.json()) if r.status_code == 200 else 0

    def tree_paths(self, full_name: str, branch: str) -> list[str]:
        r = self.http.get(f"{API}/repos/{full_name}/git/trees/{branch}", params={"recursive": "1"}, headers=self._auth())
        if r.status_code != 200:
            return []
        return [t["path"] for t in r.json().get("tree", []) if t.get("type") == "blob"]
