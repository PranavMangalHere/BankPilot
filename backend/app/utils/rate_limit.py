"""Small in-memory sliding-window rate limiter exposed as FastAPI dependencies.

Per-process only: fine for a single worker. Behind several workers, swap the store
for Redis (same `check` interface).
"""
import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status

from app.config import settings
from app.dependencies import get_current_user
from app.models import User


class RateLimiter:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._clock = clock

    def check(self, key: str, limit: int, window_seconds: int) -> int | None:
        """Record a hit. Returns None if allowed, else seconds until a slot frees up."""
        now = self._clock()
        hits = self._hits[key]
        while hits and now - hits[0] >= window_seconds:
            hits.popleft()
        if len(hits) >= limit:
            return max(1, int(window_seconds - (now - hits[0])) + 1)
        hits.append(now)
        return None

    def reset(self) -> None:
        self._hits.clear()


limiter = RateLimiter()

# (limit, window seconds)
LOGIN = (10, 300)
RECOMMEND = (20, 60)
OTP_REQUEST = (5, 600)
CHAT_MESSAGE = (30, 60)
BOOKING = (10, 60)


def _reject(retry_after: int) -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        "Too many requests. Please try again later.",
        headers={"Retry-After": str(retry_after)},
    )


def limit_by_user(scope: str, rule: tuple[int, int]):
    """Dependency: limit per authenticated user (runs after auth, so 401 comes first)."""

    def dependency(current_user: User = Depends(get_current_user)) -> None:
        if not settings.RATE_LIMITS_ENABLED:
            return
        retry = limiter.check(f"{scope}:user:{current_user.user_id}", *rule)
        if retry is not None:
            raise _reject(retry)

    return dependency


def limit_by_ip(scope: str, rule: tuple[int, int]):
    """Dependency for unauthenticated routes such as login."""

    def dependency(request: Request) -> None:
        if not settings.RATE_LIMITS_ENABLED:
            return
        host = request.client.host if request.client else "unknown"
        retry = limiter.check(f"{scope}:ip:{host}", *rule)
        if retry is not None:
            raise _reject(retry)

    return dependency
