from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.schemas.student import (
    StudentCreate,
    StudentUpdate,
    StudentResponse,
    StudentStatistics,
    StudentStatisticsWithName
)
from app.crud import student as crud_student

router = APIRouter(prefix="/students", tags=["students"])


@router.get("/statistics", response_model=List[StudentStatisticsWithName])
async def get_all_students_statistics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Статистика всех учеников репетитора"""
    return await crud_student.get_all_students_statistics(db, current_user.id)


@router.get("", response_model=List[StudentResponse])
async def get_students(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    is_active: Optional[bool] = None,
    group: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Список учеников репетитора"""
    return await crud_student.get_students(
        db=db,
        tutor_id=current_user.id,
        skip=skip,
        limit=limit,
        is_active=is_active,
        group=group
    )


@router.post("", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
async def create_student(
    student_data: StudentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Создать ученика"""
    return await crud_student.create_student(db, student_data, current_user.id)


@router.get("/{student_id}", response_model=StudentResponse)
async def get_student(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Получить ученика по ID"""
    student = await crud_student.get_student(db, student_id, current_user.id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )
    return student


@router.put("/{student_id}", response_model=StudentResponse)
async def update_student(
    student_id: int,
    student_update: StudentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Обновить ученика"""
    student = await crud_student.update_student(db, student_id, current_user.id, student_update)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )
    return student


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Удалить ученика"""
    deleted = await crud_student.delete_student(db, student_id, current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )
    return None


@router.get("/{student_id}/lessons")
async def get_student_lessons(
    student_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    include_cancelled: bool = True,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Занятия ученика"""
    lessons = await crud_student.get_student_lessons(
        db=db,
        student_id=student_id,
        tutor_id=current_user.id,
        skip=skip,
        limit=limit,
        include_cancelled=include_cancelled
    )
    if not lessons and not await crud_student.get_student(db, student_id, current_user.id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )
    return lessons


@router.get("/{student_id}/statistics", response_model=StudentStatistics)
async def get_student_statistics(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Статистика ученика"""
    stats = await crud_student.get_student_statistics(db, student_id, current_user.id)
    if not stats:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found"
        )
    return stats