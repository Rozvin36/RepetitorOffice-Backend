from fastapi import APIRouter, Depends, HTTPException, status, Query
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from datetime import datetime
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.schemas.lesson import LessonCreate, LessonUpdate, LessonResponse, LessonStatistics, LessonBatchCreate, \
    LessonBatchDelete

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
    group_name: Optional[str] = None,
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
        group_name=group_name,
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
    lesson = await crud_lesson.create_lesson(db, lesson_data, current_user.id)
    if not lesson:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )
    return lesson


@router.get("/{lesson_id}", response_model=LessonResponse)
async def get_lesson(
    lesson_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Получить занятие по ID"""
    lesson = await crud_lesson.get_lesson(db, lesson_id, current_user.id)
    if not lesson:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson not found"
        )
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
        f"PUT /lessons/{lesson_id} by user {current_user.id}, data: {lesson_update.model_dump(exclude_unset=True)}"
    )

    lesson = await crud_lesson.update_lesson(db, lesson_id, current_user.id, lesson_update)
    if not lesson:
        logger.warning(f"Lesson {lesson_id} not found for user {current_user.id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson not found"
        )
    logger.info(f"Lesson {lesson_id} updated successfully")
    return lesson

@router.delete("/batch", status_code=204)
async def delete_lessons_batch(
    batch_data: LessonBatchDelete,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Удалить несколько занятий"""
    deleted = await crud_lesson.delete_lessons_batch(
        db=db,
        lesson_ids=batch_data.lesson_ids,
        tutor_id=current_user.id,
        delete_mode=batch_data.delete_mode
    )
    if deleted == 0:
        raise HTTPException(404, "Lessons not found")
    return None

@router.delete("/{lesson_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lesson(
    lesson_id: int,
    delete_mode: str = Query("single", pattern="^(single|all_student|future_weekday|future_weekday_time)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Удалить занятие"""
    deleted_count = await crud_lesson.delete_lesson(
        db=db,
        lesson_id=lesson_id,
        tutor_id=current_user.id,
        delete_mode=delete_mode
    )
    if deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson not found"
        )
    return None


@router.post("/{lesson_id}/cancel", response_model=LessonResponse)
async def cancel_lesson(
    lesson_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Отменить занятие"""
    lesson = await crud_lesson.cancel_lesson(db, lesson_id, current_user.id)
    if not lesson:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson not found"
        )
    return lesson


@router.post("/{lesson_id}/pay", response_model=LessonResponse)
async def pay_lesson(
    lesson_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Отметить занятие как оплаченное"""
    lesson = await crud_lesson.pay_lesson(db, lesson_id, current_user.id)
    if not lesson:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson not found"
        )
    return lesson

@router.post("/batch", response_model=List[LessonResponse], status_code=201)
async def create_lessons_batch(
    batch_data: LessonBatchCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Создать несколько занятий"""
    lessons = await crud_lesson.create_lessons_batch(
        db=db,
        lessons_data=batch_data.lessons,
        tutor_id=current_user.id
    )
    return lessons

