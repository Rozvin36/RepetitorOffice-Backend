from fastapi import APIRouter, Depends, status, Query
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from datetime import datetime
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.core.exceptions import LessonNotFoundError
from app.models.user import User
from app.schemas.lesson import LessonCreate, LessonUpdate, LessonResponse, LessonStatistics, LessonBatchCreateResponse

from app.crud import lesson as crud_lesson

router = APIRouter(prefix="/lessons", tags=["lessons"])
logger = logging.getLogger(__name__)

@router.get("/statistics", response_model=LessonStatistics)
async def get_lessons_statistics(
    period: Optional[str] = Query(None, pattern="^(day|week|month)$"),
    date: Optional[datetime] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Статистика по занятиям"""
    return await crud_lesson.get_lessons_statistics(
        db=db,
        tutor_id=current_user.id,
        period=period,
        date=date,
        start_date=start_date,
        end_date=end_date
    )


@router.get("", response_model=List[LessonResponse])
async def get_lessons(
    period: Optional[str] = Query(None, pattern="^(day|week|month)$"),
    date: Optional[datetime] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    student_id: Optional[int] = None,
    group_id: Optional[int] = None,
    is_cancelled: Optional[bool] = None,
    is_paid: Optional[bool] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Список занятий с фильтрами"""
    return await crud_lesson.get_lessons(
        db=db,
        tutor_id=current_user.id,
        period=period,
        date=date,
        start_date=start_date,
        end_date=end_date,
        student_id=student_id,
        group_id=group_id,
        is_cancelled=is_cancelled,
        is_paid=is_paid,
        skip=skip,
        limit=limit
    )


@router.post("", response_model=LessonResponse, status_code=status.HTTP_201_CREATED)
async def create_lesson(
    lesson_data: LessonCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Создать занятие"""
    return await crud_lesson.create_lesson(db, lesson_data, current_user.id)


@router.get("/{lesson_id}", response_model=LessonResponse)
async def get_lesson(
    lesson_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Получить занятие по ID"""
    lesson = await crud_lesson.get_lesson(db, lesson_id, current_user.id)
    if not lesson:
        raise LessonNotFoundError()
    return lesson


@router.put("/{lesson_id}", response_model=LessonResponse)
async def update_lesson(
    lesson_id: int,
    lesson_update: LessonUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Обновить занятие"""
    logger.info(
        "PUT /lessons/%s | tutor=%s | payload=%s",
        lesson_id,
        current_user.id,
        lesson_update.model_dump(exclude_unset=True),
    )
    result = await crud_lesson.update_lesson(db, lesson_id, current_user.id, lesson_update)
    logger.info("PUT /lessons/%s | result is_paid=%s", lesson_id, result.is_paid)
    return result


@router.delete("/{lesson_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lesson(
    lesson_id: int,
    delete_mode: str = Query(
        "single",
        pattern="^(single|future_all|future_weekday|future_weekday_time)$",
    ),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Удалить занятие"""
    await crud_lesson.delete_lesson(db, lesson_id, current_user.id, delete_mode)
    return None


@router.post("/batch", response_model=LessonBatchCreateResponse, status_code=201)
async def create_lessons_batch(
    batch_data: List[LessonCreate],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Создать серию занятий. Плохие попадают в errors."""
    return await crud_lesson.create_lessons_batch(
        db=db,
        lessons_data=batch_data,
        tutor_id=current_user.id,
    )


@router.post("/{lesson_id}/cancel", response_model=LessonResponse)
async def cancel_lesson(
    lesson_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Отменить занятие"""
    return await crud_lesson.cancel_lesson(db, lesson_id, current_user.id)


@router.post("/{lesson_id}/pay", response_model=LessonResponse)
async def pay_lesson(
    lesson_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Отметить занятие как оплаченное"""
    return await crud_lesson.pay_lesson(db, lesson_id, current_user.id)