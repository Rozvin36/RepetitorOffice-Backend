from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.schemas.stats import StudentStatsResponse
from app.crud import stats as crud_stats

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/students/{student_id}", response_model=StudentStatsResponse)
async def get_student_stats(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Полная статистика ученика"""
    result = await crud_stats.get_student_stats(
        db=db,
        student_id=student_id,
        tutor_id=current_user.id
    )
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )
    return result