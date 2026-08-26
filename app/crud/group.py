from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from app.models.student import Student


async def get_groups(db: AsyncSession, tutor_id: int) -> List[str]:
    """Получить все уникальные группы репетитора"""
    result = await db.execute(
        select(Student.groups).where(Student.tutor_id == tutor_id)
    )
    all_groups = result.scalars().all()

    unique_groups = set()
    for groups_list in all_groups:
        if groups_list:
            unique_groups.update(groups_list)

    return sorted(unique_groups)


async def get_students_by_group(db: AsyncSession, tutor_id: int, group_name: str) -> List[Student]:
    """Получить учеников в конкретной группе"""
    result = await db.execute(
        select(Student).where(
            Student.tutor_id == tutor_id,
            Student.groups.any(group_name)
        )
    )
    return result.scalars().all()