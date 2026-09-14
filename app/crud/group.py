from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional

from sqlalchemy.orm.attributes import flag_modified

from app.core.exceptions import GroupNameConflictError, GroupNotFoundError, StudentNotFoundError
from app.crud.student import get_student
from app.crud.user import get_user_by_id
from app.models.student import Student


async def create_group(db: AsyncSession, tutor_id: int, name: str, color: Optional[str] = None) -> dict:
    """Создать пустую группу"""
    user = await get_user_by_id(db, tutor_id)

    colors = user.group_colors or {}
    # Проверяем, что группа не существует
    if name in colors:
        raise GroupNameConflictError()

    colors[name] = color or "#000000"
    user.group_colors = colors

    flag_modified(user, "group_colors")

    await db.commit()
    await db.refresh(user)

    return {"name": name, "color": colors[name], "students_count": 0}


async def add_student_to_group(db: AsyncSession, tutor_id: int, student_id: int, group_name: str) -> None:
    """Добавление ученика в группу"""
    # Проверяем, что группа существует
    user = await get_user_by_id(db, tutor_id)
    if group_name not in (user.group_colors or {}):
        raise GroupNotFoundError()

    # Проверяем, что ученик принадлежит репетитору
    student = await get_student(db, student_id, tutor_id)
    if not student:
        raise StudentNotFoundError()

    groups = student.groups or []
    if group_name not in groups:
        groups.append(group_name)
        student.groups = groups
        await db.commit()
        await db.refresh(student)



async def remove_student_from_group(db: AsyncSession, tutor_id: int, student_id: int, group_name: str) -> None:
    """Убрать ученика из группы"""
    user = await get_user_by_id(db, tutor_id)
    if group_name not in (user.group_colors or {}):
        raise GroupNotFoundError()

    student = await get_student(db, student_id, tutor_id)
    if not student:
        raise StudentNotFoundError()

    groups = student.groups or []
    if group_name in groups:
        student.groups = [g for g in groups if g != group_name]
        await db.commit()
        await db.refresh(student)


async def get_groups(db: AsyncSession, tutor_id: int) -> List[dict]:
    """Получить все группы с количеством учеников"""
    user = await get_user_by_id(db, tutor_id)

    colors = user.group_colors or {}

    # Считаем учеников в каждой группе
    result = await db.execute(
        select(Student.groups).where(Student.tutor_id == tutor_id)
    )
    all_groups = result.scalars().all()

    groups_count = {}
    for groups_list in all_groups:
        if groups_list:
            for group in groups_list:
                groups_count[group] = groups_count.get(group, 0) + 1

    # Формируем ответ
    groups = []
    for name, color in colors.items():
        groups.append({
            "name": name,
            "color": color,
            "students_count": groups_count.get(name, 0)
        })

    return groups


async def update_group(
        db: AsyncSession,
        tutor_id: int,
        old_name: str,
        new_name: Optional[str] = None,
        color: Optional[str] = None
) -> dict:
    """Обновить группу (переименовать или сменить цвет)"""
    user = await get_user_by_id(db, tutor_id)

    colors = user.group_colors or {}
    if old_name not in colors:
        raise GroupNotFoundError()

    # Переименование
    if new_name and new_name != old_name:
        if new_name in colors:
            raise GroupNameConflictError()  # Новое имя занято

        colors[new_name] = colors.pop(old_name)

        # Обновляем у учеников
        result = await db.execute(
            select(Student).where(Student.tutor_id == tutor_id)
        )
        students = result.scalars().all()
        for student in students:
            if old_name in (student.groups or []):
                student.groups = [new_name if g == old_name else g for g in student.groups]

    # Обновляем цвет
    if color:
        target_name = new_name or old_name
        colors[target_name] = color

    user.group_colors = colors
    flag_modified(user, "group_colors")

    await db.commit()
    await db.refresh(user)

    return {"name": new_name or old_name, "color": colors.get(new_name or old_name)}


async def delete_group(db: AsyncSession, tutor_id: int, name: str) -> None:
    """Удалить группу (ученики остаются)"""
    user = await get_user_by_id(db, tutor_id)

    colors = user.group_colors or {}
    if name not in colors:
        raise GroupNotFoundError()

    del colors[name]
    user.group_colors = colors
    flag_modified(user, "group_colors")

    # Убираем группу у учеников
    result = await db.execute(
        select(Student).where(Student.tutor_id == tutor_id)
    )
    students = result.scalars().all()
    for student in students:
        if name in (student.groups or []):
            student.groups = [g for g in student.groups if g != name]



async def get_students_by_group(db: AsyncSession, tutor_id: int, group_name: str) -> List[Student]:
    """Получить учеников в конкретной группе"""
    user = await get_user_by_id(db, tutor_id)

    colors = user.group_colors or {}
    if group_name not in colors:
        raise GroupNotFoundError()

    result = await db.execute(
        select(Student).where(
            Student.tutor_id == tutor_id,
            Student.groups.any(group_name)
        )
    )
    return result.scalars().all()


async def set_group_color(db: AsyncSession, tutor_id: int, group_name: str, color: str) -> dict:
    """Установить цвет группы"""
    user = await get_user_by_id(db, tutor_id)

    colors = user.group_colors or {}
    if group_name not in colors:
        raise GroupNotFoundError()

    colors[group_name] = color
    user.group_colors = colors
    flag_modified(user, "group_colors")

    await db.commit()
    await db.refresh(user)
    return colors


async def get_group_colors(db: AsyncSession, tutor_id: int) -> dict:
    """Получить цвета групп"""
    user = await get_user_by_id(db, tutor_id)
    return user.group_colors or {}