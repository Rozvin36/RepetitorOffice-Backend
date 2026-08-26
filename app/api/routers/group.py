from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.schemas.group import GroupListResponse, GroupStudentsResponse
from app.crud import group as crud_group

router = APIRouter(prefix="/groups", tags=["groups"])


@router.get("", response_model=GroupListResponse)
async def get_groups(
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    """Список всех групп репетитора"""
    groups = await crud_group.get_groups(db, current_user.id)
    return GroupListResponse(groups=groups)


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