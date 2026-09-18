from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, Time
from typing import Optional, Sequence
from datetime import datetime, timedelta

from sqlalchemy.orm import selectinload

from app.core.exceptions import LessonConflictError, LessonNotFoundError, StudentNotFoundError, GroupNotFoundError, \
    AppError, ValidationError
from app.core.utils import get_date_range
from app.models.lesson import Lesson

from app.crud.student import get_student
from app.crud.group import get_group

from app.schemas.lesson import LessonCreate, LessonUpdate

async def _check_lesson_overlap(
        db: AsyncSession,
        tutor_id: int,
        start_time: Optional[datetime],
        end_time: Optional[datetime] = None,
        exclude_lesson_id: Optional[int] = None,
) -> bool:
    if not start_time:
        return False
    if not end_time:
        end_time = start_time + timedelta(hours=1)

    conditions = [
        Lesson.tutor_id == tutor_id,
        Lesson.is_cancelled == False,
        Lesson.start_time < end_time,
        func.coalesce(Lesson.end_time, Lesson.start_time + timedelta(hours=1)) > start_time,
    ]
    if exclude_lesson_id:
        conditions.append(Lesson.id != exclude_lesson_id)

    result = await db.execute(select(Lesson.id).where(and_(*conditions)))
    return result.scalar_one_or_none() is not None

async def get_lesson(db: AsyncSession, lesson_id: int, tutor_id: int) -> Optional[Lesson]:
    """Получить занятие по ID (только своё)"""
    result = await db.execute(
        select(Lesson)
        .options(selectinload(Lesson.group))
        .where(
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
        group_id: Optional[int] = None,
        is_cancelled: Optional[bool] = None,
        is_paid: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
) -> Sequence[Lesson]:
    """Получить занятия с фильтрами"""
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

    if group_id:
        conditions.append(Lesson.group_id == group_id)

    if is_cancelled is not None:
        conditions.append(Lesson.is_cancelled == is_cancelled)

    if is_paid is not None:
        conditions.append(Lesson.is_paid == is_paid)

    query = (
        select(Lesson)
        .options(selectinload(Lesson.group))
        .where(and_(*conditions))
        .order_by(Lesson.start_time)
        .offset(skip)
        .limit(limit)
    )

    result = await db.execute(query)
    return result.scalars().all()


async def create_lesson(db, lesson_data, tutor_id) -> Lesson:
    if lesson_data.student_id:
        student = await get_student(db, lesson_data.student_id, tutor_id)
        if not student:
            raise StudentNotFoundError()

    if lesson_data.group_id:
        group = await get_group(db, lesson_data.group_id, tutor_id)
        if not group:
            raise GroupNotFoundError()

    has_overlap = await _check_lesson_overlap(
        db, tutor_id,
        start_time=lesson_data.start_time,
        end_time=lesson_data.end_time,
    )
    if has_overlap:
        raise LessonConflictError()

    lesson = Lesson(
        tutor_id=tutor_id,
        student_id=lesson_data.student_id,
        group_id=lesson_data.group_id,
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
    await db.flush()
    return await get_lesson(db, lesson.id, tutor_id)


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

    # 1. Смена цели
    if lesson_update.student_id is not None:
        student = await get_student(db, lesson_update.student_id, tutor_id)
        if not student:
            raise StudentNotFoundError()
        lesson.student_id = lesson_update.student_id
        lesson.group_id = None

    elif lesson_update.group_id is not None:
        group = await get_group(db, lesson_update.group_id, tutor_id)
        if not group:
            raise GroupNotFoundError()
        lesson.group_id = lesson_update.group_id
        lesson.student_id = None

    # 2. Время
    target_start = lesson_update.start_time if lesson_update.start_time is not None else lesson.start_time
    target_end = lesson_update.end_time if lesson_update.end_time is not None else lesson.end_time

    if target_end is not None and target_end <= target_start:
        raise ValidationError("end_time must be after start_time")

    # 3. Overlap
    has_overlap = await _check_lesson_overlap(
        db, tutor_id,
        start_time=target_start,
        end_time=target_end,
        exclude_lesson_id=lesson_id,
    )
    if has_overlap:
        raise LessonConflictError()

    # 4. Остальные поля (цель уже обработана)
    update_data = lesson_update.model_dump(exclude_unset=True)
    update_data.pop("student_id", None)
    update_data.pop("group_id", None)

    for field, value in update_data.items():
        setattr(lesson, field, value)

    await db.flush()
    return await get_lesson(db, lesson.id, tutor_id)

def _lesson_target_condition(lesson: Lesson):
    """Условие 'та же цель': student_id для студенческих, group_id для групповых."""
    if lesson.student_id is not None:
        return Lesson.student_id == lesson.student_id
    return Lesson.group_id == lesson.group_id

async def delete_lesson(
    db: AsyncSession,
    lesson_id: int,
    tutor_id: int,
    delete_mode: str = "single",
) -> int:
    """Удалить занятие с разными режимами. Возвращает количество удалённых.

    Режимы:
        single              — только это занятие
        future_all                 — будущие занятия этой цели (студента или группы)
        future_weekday      — будущие занятия этой цели в тот же день недели
        future_weekday_time — будущие занятия этой цели в тот же день недели и время
    TODO:
        Лишний JOIN на group — техдолг.
    """
    lesson = await get_lesson(db, lesson_id, tutor_id)
    if not lesson:
        raise LessonNotFoundError()

    if delete_mode == "single":
        await db.delete(lesson)
        await db.flush()
        return 1

    target_cond = _lesson_target_condition(lesson)

    if delete_mode == "future_all":
        conditions = [
            Lesson.tutor_id == tutor_id,
            target_cond,
            Lesson.start_time >= lesson.start_time,
        ]

    elif delete_mode == "future_weekday":
        target_weekday = lesson.start_time.weekday()
        pg_weekday = (target_weekday + 1) % 7
        conditions = [
            Lesson.tutor_id == tutor_id,
            target_cond,
            Lesson.start_time >= lesson.start_time,
            func.extract("dow", Lesson.start_time) == pg_weekday,
        ]

    elif delete_mode == "future_weekday_time":
        target_weekday = lesson.start_time.weekday()
        pg_weekday = (target_weekday + 1) % 7
        target_time = lesson.start_time.time()
        conditions = [
            Lesson.tutor_id == tutor_id,
            target_cond,
            Lesson.start_time >= lesson.start_time,
            func.extract("dow", Lesson.start_time) == pg_weekday,
            func.cast(Lesson.start_time, Time) == target_time,
        ]

    else:
        raise ValidationError(f"Unknown delete mode: {delete_mode}")

    result = await db.execute(select(Lesson).where(and_(*conditions)))
    lessons = result.scalars().all()

    for l in lessons:
        await db.delete(l)

    await db.flush()
    return len(lessons)


async def cancel_lesson(db: AsyncSession, lesson_id: int, tutor_id: int) -> Lesson:
    """Отменить занятие"""
    lesson = await get_lesson(db, lesson_id, tutor_id)
    if not lesson:
        raise LessonNotFoundError()

    lesson.is_cancelled = True
    await db.flush()
    return await get_lesson(db, lesson.id, tutor_id)


async def pay_lesson(db: AsyncSession, lesson_id: int, tutor_id: int) -> Lesson:
    """Отметить занятие как оплаченное"""
    lesson = await get_lesson(db, lesson_id, tutor_id)
    if not lesson:
        raise LessonNotFoundError()

    lesson.is_paid = True
    await db.flush()
    return await get_lesson(db, lesson.id, tutor_id)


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


def _overlaps_prepared(lesson_data: LessonCreate, prepared: list[Lesson]) -> bool:
    """Есть ли пересечение с уже подготовленными занятиями батча."""
    new_start = lesson_data.start_time
    new_end = lesson_data.end_time or (new_start + timedelta(hours=1))

    for existing in prepared:
        old_start = existing.start_time
        old_end = existing.end_time or (old_start + timedelta(hours=1))

        # Пересечение: old_start < new_end AND new_start < old_end
        if old_start < new_end and new_start < old_end:
            return True

    return False


async def create_lessons_batch(
    db: AsyncSession,
    lessons_data: list[LessonCreate],
    tutor_id: int,
) -> dict:
    """Создать серию занятий. Возвращает {created, errors}.

    Плохие занятия попадают в errors, хорошие создаются.
    Overlap проверяется и с БД, и внутри батча (атомарно для каждого элемента).
    """
    cache: dict = {}          # {(kind, id): True} — кэш проверок цели
    prepared: list[Lesson] = []   # несохранённые Lesson
    errors: list[dict] = []

    for i, lesson_data in enumerate(lessons_data):
        try:
            # 1. Проверка цели (с кэшем)
            if lesson_data.student_id is not None:
                key = ("student", lesson_data.student_id)
                if key not in cache:
                    student = await get_student(db, lesson_data.student_id, tutor_id)
                    if not student:
                        raise StudentNotFoundError()
                    cache[key] = True

            elif lesson_data.group_id is not None:
                key = ("group", lesson_data.group_id)
                if key not in cache:
                    group = await get_group(db, lesson_data.group_id, tutor_id)
                    if not group:
                        raise GroupNotFoundError()
                    cache[key] = True

            # 2. Overlap с БД
            if await _check_lesson_overlap(
                db, tutor_id,
                start_time=lesson_data.start_time,
                end_time=lesson_data.end_time,
            ):
                raise LessonConflictError()

            # 3. Overlap с уже подготовленными в батче
            if _overlaps_prepared(lesson_data, prepared):
                raise LessonConflictError()

            # 4. Собираем Lesson (не сохраняем)
            lesson = Lesson(
                tutor_id=tutor_id,
                student_id=lesson_data.student_id,
                group_id=lesson_data.group_id,
                start_time=lesson_data.start_time,
                end_time=lesson_data.end_time,
                discipline=lesson_data.discipline,
                topic=lesson_data.topic,
                homework=lesson_data.homework,
                score=lesson_data.score,
                price=lesson_data.price,
                homework_progress=lesson_data.homework_progress or {},
            )
            prepared.append(lesson)

        except AppError as exc:
            errors.append({"index": i, "detail": exc.detail})

    # 5. Сохраняем всё разом
    if prepared:
        db.add_all(prepared)
        await db.flush()
        # перезагрузить каждый с eager load
        for i, lesson in enumerate(prepared):
            prepared[i] = await get_lesson(db, lesson.id, tutor_id)

    return {"created": prepared, "errors": errors}