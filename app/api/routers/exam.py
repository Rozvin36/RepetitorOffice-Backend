from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.models.exam import ExamType
from app.schemas.exam import ExamCreate, ExamUpdate, ExamResponse
from app.crud import exam as crud_exam

router = APIRouter(prefix="/exams", tags=["exams"])


@router.post("", response_model=ExamResponse, status_code=status.HTTP_201_CREATED)
async def create_exam(
    exam_data: ExamCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Создать экзамен"""
    exam = await crud_exam.create_exam(db, exam_data, current_user.id)
    if not exam:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid exam data"
        )
    return exam


@router.get("", response_model=List[ExamResponse])
async def get_exams(
    student_id: Optional[int] = None,
    exam_type: Optional[ExamType] = None,
    subject: Optional[str] = None,
    discipline: Optional[str] = None,
    period: Optional[str] = Query(None, pattern="^(day|week|month)$"),
    date: Optional[datetime] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Список экзаменов с фильтрами"""
    return await crud_exam.get_exams(
        db=db,
        tutor_id=current_user.id,
        student_id=student_id,
        exam_type=exam_type,
        subject=subject,
        discipline=discipline,
        period=period,
        date=date,
        start_date=start_date,
        end_date=end_date,
        skip=skip,
        limit=limit
    )


@router.get("/{exam_id}", response_model=ExamResponse)
async def get_exam(
    exam_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Получить экзамен по ID"""
    exam = await crud_exam.get_exam(db, exam_id, current_user.id)
    if not exam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exam not found"
        )
    return exam


@router.put("/{exam_id}", response_model=ExamResponse)
async def update_exam(
    exam_id: int,
    exam_update: ExamUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Обновить экзамен"""
    exam = await crud_exam.update_exam(db, exam_id, current_user.id, exam_update)
    if not exam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exam not found"
        )
    return exam


@router.delete("/{exam_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_exam(
    exam_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Удалить экзамен"""
    deleted = await crud_exam.delete_exam(db, exam_id, current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exam not found"
        )
    return None