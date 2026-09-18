from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.exceptions import RateLimitError
from app.core.redis_client import r
from app.models import User

LIMIT_BY_SECOND = 12                  # глобальный, по IP
LIMIT_STRICT_BY_SECOND = 2            # строгий, по user_id
LIMIT_AUTH_BY_MINUTE = 10             # auth, по IP


class RateLimitMiddleware(BaseHTTPMiddleware):
    """12 req/sec на IP. Срабатывает до роутинга."""
    async def dispatch(self, request: Request, call_next):
        # Пропускаем OPTIONS запросы (CORS)
        if request.method == "OPTIONS":
            return await call_next(request)

        # Ключ по IP
        key = f"rate_limit:{request.client.host}"

        current = await r.incr(key)
        if current == 1:
            await r.expire(key, 1)  # 1 секунда
        if current > LIMIT_BY_SECOND:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests, try again later"}
            )

        response = await call_next(request)
        return response

async def strict_rate_limit(current_user: User) -> None:
    """2 req/sec на user_id. Для тяжёлых операций.

    TODO: Очень на будущее, сделать для тяжелых операций
    """
    key = f"rate_limit_strict:user:{current_user.id}"
    current = await r.incr(key)
    if current == 1:
        await r.expire(key, 1)
    if current > LIMIT_STRICT_BY_SECOND:
        raise RateLimitError()

async def auth_rate_limit(request: Request) -> None:
    """10 req/min на IP. Для /auth/*."""
    key = f"rate_limit_auth:{request.client.host}"
    current = await r.incr(key)
    if current == 1:
        await r.expire(key, 60)
    if current > LIMIT_AUTH_BY_MINUTE:
        raise RateLimitError()