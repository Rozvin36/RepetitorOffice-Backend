from fastapi import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from .redis_client import r

LIMIT_BY_SECOND = 12

class RateLimitMiddleware(BaseHTTPMiddleware):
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