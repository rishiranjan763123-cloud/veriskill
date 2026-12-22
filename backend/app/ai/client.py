import json
import re
from pathlib import Path

from app.core.config import get_settings

PROMPT_DIR = Path(__file__).parent / "prompts"


class AIUnavailable(Exception):
    """Raised when no API key is configured or the provider cannot be reached."""


def load_prompt(name: str, **variables) -> str:
    text = (PROMPT_DIR / f"{name}.md").read_text(encoding="utf-8")
    for key, value in variables.items():
        text = text.replace("{{" + key + "}}", str(value))
    return text


class AIClient:
    def __init__(self, api_key: str, model: str, timeout: int):
        import anthropic

        self.model = model
        self._client = anthropic.Anthropic(api_key=api_key, timeout=timeout, max_retries=2)

    def complete(self, system: str, user: str, max_tokens: int = 800, temperature: float = 0.2) -> str:
        try:
            msg = self._client.messages.create(
                model=self.model, max_tokens=max_tokens, temperature=temperature, system=system,
                messages=[{"role": "user", "content": user}],
            )
        except Exception as exc:
            raise AIUnavailable(str(exc)) from exc
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()


def get_ai_client() -> AIClient:
    s = get_settings()
    if not s.anthropic_api_key:
        raise AIUnavailable("ANTHROPIC_API_KEY is not set")
    return AIClient(s.anthropic_api_key, s.anthropic_model, s.ai_timeout_seconds)


def extract_json(text: str):
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"(\[.*\]|\{.*\})", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        raise
