import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.errors import TooManyRequests

_hits: dict[str, deque] = defaultdict(deque)


def reset_rate_limits() -> None:
    _hits.clear()


class RateLimiter:
    """Simple in-process sliding window. Swap for a Redis-backed limiter when running several API replicas."""

    def __init__(self, limit: int, window_seconds: int, scope: str = "default"):
        self.limit, self.window, self.scope = limit, window_seconds, scope

    def __call__(self, request: Request) -> None:
        ip = request.client.host if request.client else "unknown"
        key = f"{self.scope}:{ip}"
        now = time.monotonic()
        q = _hits[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise TooManyRequests("Too many requests. Please try again shortly.")
        q.append(now)
