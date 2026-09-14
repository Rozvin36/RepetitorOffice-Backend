from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, Time
from typing import Optional, Sequence
from datetime import datetime, timedelta

from app.core.exceptions import LessonConflictError, LessonNotFoundError, ValidationError, StudentNotFoundError, \
    GroupNotFoundError, AppError
from app.models.lesson import Lesson

from app.crud.student import get_student
from app.crud.group import get_groups

from app.schemas.lesson import LessonCreate, LessonUpdate


async def check_lesson_overlap(
        db: AsyncSession,
        tutor_id: int,
        student_id: Optional[int] = None,
        group_name: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        exclude_lesson_id: Optional[int] = None
) -> bool:
    """Проверяет пересечение занятий. True - есть пересечение."""

    if not start_time:
        return False

    # Если нет end_time - считаем занятие длится 1 час
    if not end_time:
        end_time = start_time + timedelta(hours=1)

    conditions = [
        Lesson.tutor_id == tutor_id,
        Lesson.is_cancelled == False,
        Lesson.start_time < end_time,
        func.coalesce(Lesson.end_time, Lesson.start_time + timedelta(hours=1)) > start_time
    ]

    # Проверяем для ученика или группы
    if student_id:
        conditions.append(Lesson.student_id == student_id)
    elif group_name:
        conditions.append(Lesson.group_name == group_name)

    # Исключаем текущее занятие при обновлении
    if exclude_lesson_id:
        conditions.append(Lesson.id != exclude_lesson_id)

    result = await db.execute(
        select(Lesson.id).where(and_(*conditions))
    )
    return result.scalar_one_or_none() is not None

def get_date_range(period: str, date: datetime) -> Optional[tuple[datetime, datetime]]:
    """Вычисляет диапазон дат для периода. Возвращает None для неизвестного периода."""
    if period == "day":
        start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
    elif period == "week":
        start = date - timedelta(days=date.weekday())
        start = start.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=7)
    elif period == "month":
        start = date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1, day=1)
        else:
            end = start.replace(month=start.month + 1, day=1)
    else:
        return None
    return start, end


async def get_lesson(db: AsyncSession, lesson_id: int, tutor_id: int) -> Optional[Lesson]:
    """Получить занятие по ID (только своё)"""
    result = await db.execute(
        select(Lesson).where(
            and_(
                Lesson.id == lesson_id,
                Lesson.tutor_id == tutor_id
            )
        )
    )
    return result.scalar_one_or_none()


async def get_lessons(
        db: AsyncSession,
        tutor_id: int,
        period: Optional[str] = None,
        date: Optional[datetime] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        student_id: Optional[int] = None,
        group_name: Optional[str] = None,
        is_cancelled: Optional[bool] = None,
        is_paid: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
) -> Sequence[Lesson]:
    """Получить занятия с фильтрами"""
    from app.crud.finance import auto_pay_overdue_lessons
    # Автосписание долгов для учеников с балансом
    if student_id:
        # Для конкретного ученика
        await auto_pay_overdue_lessons(db, student_id, tutor_id)
    else:
        # Для всех учеников с просроченными долгами
        students_result = await db.execute(
            select(Lesson.student_id).where(
                and_(
                    Lesson.tutor_id == tutor_id,
                    Lesson.is_paid == False,
                    Lesson.is_cancelled == False,
                    Lesson.start_time < datetime.now()
                )
            ).distinct()
        )
        for (sid,) in students_result.all():
            if sid:
                await auto_pay_overdue_lessons(db, sid, tutor_id)

    conditions = [Lesson.tutor_id == tutor_id]

    # Фильтры по датам
    if period:
        current_date = date or datetime.now()
        date_range = get_date_range(period, current_date)
        if date_range:
            start, end = date_range
            conditions.append(Lesson.start_time >= start)
            conditions.append(Lesson.start_time < end)
    elif start_date and end_date:
        conditions.append(Lesson.start_time >= start_date)
        conditions.append(Lesson.start_time < end_date)
    elif start_date:
        conditions.append(Lesson.start_time >= start_date)
    elif end_date:
        conditions.append(Lesson.start_time < end_date)

    if student_id:
        conditions.append(Lesson.student_id == student_id)

    if group_name:
        conditions.append(Lesson.group_name == group_name)

    if is_cancelled is not None:
        conditions.append(Lesson.is_cancelled == is_cancelled)

    if is_paid is not None:
        conditions.append(Lesson.is_paid == is_paid)

    query = select(Lesson).where(and_(*conditions))
    query = query.order_by(Lesson.start_time).offset(skip).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()


async def create_lesson(db: AsyncSession, lesson_data: LessonCreate, tutor_id: int) -> Lesson:
    """Создать занятие"""
    # Если занятие для ученика - проверяем, что он принадлежит репетитору
    if lesson_data.student_id:
        student = await get_student(db, lesson_data.student_id, tutor_id)
        if not student:
            raise StudentNotFoundError()

    # Если занятие для группы - проверяем, что она принадлежит репетитору
    if lesson_data.group_name:
        groups = await get_groups(db, tutor_id)
        group_names = {g["name"] for g in groups}
        if lesson_data.group_name not in group_names:
            raise GroupNotFoundError()

    has_overlap = await check_lesson_overlap(
        db=db,
        tutor_id=tutor_id,
        student_id=lesson_data.student_id,
        group_name=lesson_data.group_name,
        start_time=lesson_data.start_time,
        end_time=lesson_data.end_time
    )
    if has_overlap:
        raise LessonConflictError()

    lesson = Lesson(
        tutor_id=tutor_id,
        student_id=lesson_data.student_id,
        group_name=lesson_data.group_name,
        start_time=lesson_data.start_time,
        end_time=lesson_data.end_time,
        discipline=lesson_data.discipline,
        topic=lesson_data.topic,
        homework=lesson_data.homework,
        score=lesson_data.score,
        price=lesson_data.price,
        homework_progress=lesson_data.homework_progress or {},
    )
    db.add(lesson)
    await db.commit()
    await db.refresh(lesson)
    return lesson


async def update_lesson(
        db: AsyncSession,
        lesson_id: int,
        tutor_id: int,
        lesson_update: LessonUpdate
) -> Lesson:
    """Обновить занятие (только переданные поля)"""
    lesson = await get_lesson(db, lesson_id, tutor_id)
    if not lesson:
        raise LessonNotFoundError()

    # Проверяем принадлежность
    if lesson_update.student_id:
        student = await get_student(db, lesson_update.student_id, tutor_id)
        if not student:
            raise StudentNotFoundError()

    has_overlap = await check_lesson_overlap(
        db=db,
        tutor_id=tutor_id,
        student_id=lesson_update.student_id,
        group_name=lesson_update.group_name,
        start_time=lesson_update.start_time,
        end_time=lesson_update.end_time,
        exclude_lesson_id = lesson_id
    )
    if has_overlap:
        raise LessonConflictError()

    update_data = lesson_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(lesson, field, value)

    await db.commit()
    await db.refresh(lesson)
    return lesson


async def delete_lesson(
        db: AsyncSession,
        lesson_id: int,
        tutor_id: int,
        delete_mode: str = "single"
) -> int:
    """Удалить занятие с разными режимами. Возвращает количество удаленных."""

    # Получаем исходное занятие
    lesson = await get_lesson(db, lesson_id, tutor_id)
    if not lesson:
        raise LessonNotFoundError()

    if delete_mode == "single":
        # Только это занятие
        await db.delete(lesson)
        await db.commit()
        return 1

    # Базовые условия для всех режимов
    conditions = [
        Lesson.tutor_id == tutor_id,
        Lesson.student_id == lesson.student_id,
        Lesson.start_time >= lesson.start_time  # начиная с текущего
    ]

    if delete_mode == "all_student":
        # Все занятия этого ученика (не только будущие)
        conditions = [
            Lesson.tutor_id == tutor_id,
            Lesson.student_id == lesson.student_id
        ]

    elif delete_mode == "future_weekday":
        # Только в этот день недели
        target_weekday = lesson.start_time.weekday()  # 0=пн, 6=вс
        # PostgreSQL: 0=воскресенье, 1=понедельник, ..., 6=суббота
        pg_weekday = (target_weekday + 1) % 7
        conditions.append(func.extract('dow', Lesson.start_time) == pg_weekday)

    elif delete_mode == "future_weekday_time":
        # В этот день недели и в это же время
        target_weekday = lesson.start_time.weekday()
        pg_weekday = (target_weekday + 1) % 7
        target_time = lesson.start_time.time()

        conditions.append(func.extract('dow', Lesson.start_time) == pg_weekday)
        conditions.append(func.cast(Lesson.start_time, Time) == target_time)

    # Выполняем запрос
    result = await db.execute(
        select(Lesson).where(and_(*conditions))
    )
    lessons = result.scalars().all()

    # Удаляем все найденные
    for l in lessons:
        await db.delete(l)

    await db.commit()
    return len(lessons)


async def cancel_lesson(db: AsyncSession, lesson_id: int, tutor_id: int) -> Lesson:
    """Отменить занятие"""
    lesson = await get_lesson(db, lesson_id, tutor_id)
    if not lesson:
        raise LessonNotFoundError()

    lesson.is_cancelled = True
    await db.commit()
    await db.refresh(lesson)
    return lesson


async def pay_lesson(db: AsyncSession, lesson_id: int, tutor_id: int) -> Lesson:
    """Отметить занятие как оплаченное"""
    lesson = await get_lesson(db, lesson_id, tutor_id)
    if not lesson:
        raise LessonNotFoundError()

    lesson.is_paid = True
    await db.commit()
    await db.refresh(lesson)
    return lesson


async def get_lessons_statistics(
        db: AsyncSession,
        tutor_id: int,
        period: Optional[str] = None,
        date: Optional[datetime] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
) -> dict:
    """Получить статистику по занятиям"""

    conditions = [Lesson.tutor_id == tutor_id]

    # Фильтры по датам
    if period:
        current_date = date or datetime.now()
        date_range = get_date_range(period, current_date)
        if date_range:
            start, end = date_range
            conditions.append(Lesson.start_time >= start)
            conditions.append(Lesson.start_time < end)
    elif start_date and end_date:
        conditions.append(Lesson.start_time >= start_date)
        conditions.append(Lesson.start_time < end_date)

    # Общее количество
    total_result = await db.execute(
        select(func.count(Lesson.id)).where(and_(*conditions))
    )
    total_lessons = total_result.scalar() or 0

    # Отмененные
    cancelled_result = await db.execute(
        select(func.count(Lesson.id)).where(
            and_(*conditions, Lesson.is_cancelled == True)
        )
    )
    cancelled_lessons = cancelled_result.scalar() or 0

    # Оплаченные
    paid_result = await db.execute(
        select(func.count(Lesson.id)).where(
            and_(*conditions, Lesson.is_paid == True, Lesson.is_cancelled == False)
        )
    )
    paid_lessons = paid_result.scalar() or 0

    # Неоплаченные
    unpaid_result = await db.execute(
        select(func.count(Lesson.id)).where(
            and_(*conditions, Lesson.is_paid == False, Lesson.is_cancelled == False)
        )
    )
    unpaid_lessons = unpaid_result.scalar() or 0

    # Доход
    income_result = await db.execute(
        select(func.sum(Lesson.price)).where(
            and_(*conditions, Lesson.is_paid == True, Lesson.is_cancelled == False)
        )
    )
    total_income = float(income_result.scalar() or 0)

    # Долги
    debt_result = await db.execute(
        select(func.sum(Lesson.price)).where(
            and_(*conditions, Lesson.is_paid == False, Lesson.is_cancelled == False)
        )
    )
    total_debt = float(debt_result.scalar() or 0)

    return {
        "total_lessons": total_lessons,
        "cancelled_lessons": cancelled_lessons,
        "paid_lessons": paid_lessons,
        "unpaid_lessons": unpaid_lessons,
        "total_income": total_income,
        "total_debt": total_debt
    }


async def create_lessons_batch(db: AsyncSession, lessons_data: list[LessonCreate], tutor_id: int,) -> list[Lesson]:
    """Создать серию занятий.

    Плохие занятия пропускаются, создаются только валидные.
    TODO: вернуть список ошибок вместе с created (вариант C).
    """
    created = []
    for lesson_data in lessons_data:
        try:
            lesson = await create_lesson(db, lesson_data, tutor_id)
            created.append(lesson)
        except AppError:
            continue
    return created


async def delete_lessons_batch(
        db: AsyncSession,
        lesson_ids: list[int],
        tutor_id: int,
        delete_mode: str = "single"
) -> int:
    """Удалить несколько занятий. Возвращает количество удаленных."""
    deleted_count = 0

    for lesson_id in lesson_ids:
        count = await delete_lesson(db, lesson_id, tutor_id, delete_mode)
        deleted_count += count

    return deleted_count