import time
from collections import defaultdict
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from app.core.exceptions import RateLimitError

LIMIT_BY_SECOND = 12
LIMIT_AUTH_BY_MINUTE = 10

_buckets: dict[str, list[float]] = defaultdict(list)


def _check(key: str, limit: int, window: int) -> bool:
    now = time.time()
    _buckets[key] = [t for t in _buckets[key] if t > now - window]
    if len(_buckets[key]) >= limit:
        return False
    _buckets[key].append(now)
    return True


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)

        key = f"rate_limit:{request.client.host}"
        if not _check(key, LIMIT_BY_SECOND, 1):
            return JSONResponse(status_code=429, content={"detail": "Too many requests"})

        return await call_next(request)


async def auth_rate_limit(request: Request) -> None:
    key = f"rate_limit_auth:{request.client.host}"
    if not _check(key, LIMIT_AUTH_BY_MINUTE, 60):
        raise RateLimitError()


async def strict_rate_limit(current_user) -> None:
    # пока не используется
    pass