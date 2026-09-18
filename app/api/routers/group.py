from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.core.exceptions import GroupNotFoundError
from app.models.user import User
from app.schemas.group import (
    GroupCreate,
    GroupUpdate,
    GroupResponse,
    GroupStudentsResponse,
    StudentToGroupRequest
)
from app.crud import group as crud_group

router = APIRouter(prefix="/groups", tags=["groups"])


@router.post("", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
async def create_group(
        group_data: GroupCreate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Создать пустую группу"""
    return await crud_group.create_group(db, current_user.id, group_data.name, group_data.color)


@router.get("/{group_id}", response_model=GroupResponse)
async def get_group(
        group_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    group = await crud_group.get_group(db, group_id, current_user.id)
    if not group:
        raise GroupNotFoundError()
    return group


@router.get("", response_model=List[GroupResponse])
async def get_groups(
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Список всех групп репетитора с количеством учеников"""
    return await crud_group.get_groups(db, current_user.id)


@router.put("/{group_id}", response_model=GroupResponse)
async def update_group(
        group_id: int,
        group_update: GroupUpdate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Обновить группу (переименовать или сменить цвет)"""
    return await crud_group.update_group(db, current_user.id, group_id, group_update.name, group_update.color)


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(
        group_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Удалить группу"""
    await crud_group.delete_group(db, current_user.id, group_id)
    return None


@router.get("/{group_id}/students", response_model=GroupStudentsResponse)
async def get_students_by_group(
        group_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Ученики в группе

    TODO: Три запроса
    """
    group = await crud_group.get_group(db, group_id, current_user.id)
    if not group:
        raise GroupNotFoundError()

    student_list = await crud_group.get_students_by_group(db, current_user.id, group_id)
    return GroupStudentsResponse(
        group_id=group.id,
        group_name=group.name,
        students=student_list,
        total=len(student_list)
    )


@router.post("/{group_id}/students", status_code=status.HTTP_201_CREATED)
async def add_student_to_group(
        group_id: int,
        request: StudentToGroupRequest,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Добавить ученика в группу"""
    await crud_group.add_student_to_group(db, current_user.id, request.student_id, group_id)
    return {"message": "Student added to group"}


@router.delete("/{group_id}/students/{student_id}")
async def remove_student_from_group(
        group_id: int,
        student_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Убрать ученика из группы"""
    await crud_group.remove_student_from_group(db, current_user.id, student_id, group_id)
    return {"message": "Student removed from group"}