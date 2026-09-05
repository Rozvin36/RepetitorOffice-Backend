from fastapi import APIRouter, Depends, HTTPException, status, Query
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
    group = await crud_group.create_group(db, current_user.id, group_data.name, group_data.color)
    if not group:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group already exists"
        )
    return group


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
    group = await crud_group.update_group(
        db,
        current_user.id,
        group_name,
        group_update.name,
        group_update.color
    )
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found or name already exists"
        )
    return group


@router.delete("/{group_name}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(
        group_name: str,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Удалить группу"""
    deleted = await crud_group.delete_group(db, current_user.id, group_name)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found"
        )
    return None


@router.get("/{group_name}/students", response_model=GroupStudentsResponse)
async def get_students_by_group(
        group_name: str,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Ученики в группе"""
    students = await crud_group.get_students_by_group(db, current_user.id, group_name)

    if not students:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found or empty"
        )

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
    added = await crud_group.add_student_to_group(
        db, current_user.id, request.student_id, group_name
    )
    if not added:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group or student not found"
        )
    return {"message": "Student added to group"}


@router.delete("/{group_name}/students/{student_id}")
async def remove_student_from_group(
        group_name: str,
        student_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Убрать ученика из группы"""
    removed = await crud_group.remove_student_from_group(
        db, current_user.id, student_id, group_name
    )
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found or not in group"
        )
    return {"message": "Student removed from group"}


@router.put("/{group_name}/color")
async def set_group_color(
        group_name: str,
        color: str = Query(..., pattern="^#[0-9A-Fa-f]{6}$"),
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Установить цвет группы"""
    colors = await crud_group.set_group_color(db, current_user.id, group_name, color)
    if not colors:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found"
        )
    return {"group_colors": colors}