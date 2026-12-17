from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db

router = APIRouter(prefix="/health", tags=["health"])


class Health(BaseModel):
    status: str
    database: str


@router.get("/", response_model=Health)
async def get_health(db: AsyncSession = Depends(get_db)) -> Health:
    """Получить текущий статус приложения и подключения к БД."""
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from exc

    return Health(status="ok", database="ok")