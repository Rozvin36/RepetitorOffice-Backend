from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.schemas.group import (
    GroupCreate,
    GroupUpdate,
    GroupResponse,
    GroupListResponse,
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


@router.get("", response_model=GroupListResponse)
async def get_groups(
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Список всех групп репетитора с количеством учеников"""
    groups = await crud_group.get_groups(db, current_user.id)
    return GroupListResponse(groups=groups)


@router.put("/{group_name}", response_model=GroupResponse)
async def update_group(
        group_name: str,
        group_update: GroupUpdate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Обновить группу (переименовать или сменить цвет)"""
    return await crud_group.update_group(db, current_user.id, group_name, group_update.name, group_update.color)


@router.delete("/{group_name}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(
        group_name: str,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Удалить группу"""
    await crud_group.delete_group(db, current_user.id, group_name)
    return None


@router.get("/{group_name}/students", response_model=GroupStudentsResponse)
async def get_students_by_group(
        group_name: str,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Ученики в группе"""
    students = await crud_group.get_students_by_group(db, current_user.id, group_name)
    return GroupStudentsResponse(
        group_name=group_name,
        students=students,
        total=len(students)
    )


@router.post("/{group_name}/students")
async def add_student_to_group(
        group_name: str,
        request: StudentToGroupRequest,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Добавить ученика в группу"""
    await crud_group.add_student_to_group(db, current_user.id, request.student_id, group_name)
    return {"message": "Student added to group"}


@router.delete("/{group_name}/students/{student_id}")
async def remove_student_from_group(
        group_name: str,
        student_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Убрать ученика из группы"""
    await crud_group.remove_student_from_group(db, current_user.id, student_id, group_name)
    return {"message": "Student removed from group"}


@router.patch("/{group_name}/color")
async def set_group_color(
        group_name: str,
        color: str = Query(..., pattern="^#[0-9A-Fa-f]{6}$"),
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Установить цвет группы"""
    colors = await crud_group.set_group_color(db, current_user.id, group_name, color)
    return {"group_colors": colors}