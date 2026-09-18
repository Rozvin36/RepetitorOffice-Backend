from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import Optional, Sequence
from datetime import datetime

from app.core.exceptions import ExamNotFoundError, InvalidScoreForExamError, InvalidSubjectForExamError, \
    StudentNotFoundError, LessonNotFoundError
from app.crud.student import get_student
from app.models.exam import Exam, ExamType
from app.schemas.exam import ExamCreate, ExamUpdate
from app.core.constants import EGE_MAX_SCORE, OGE_MAX_SCORES
from app.crud.lesson import get_lesson
from app.core.utils import get_date_range

async def get_exam(db: AsyncSession, exam_id: int, tutor_id: int) -> Optional[Exam]:
    """Получить экзамен по ID (только свой)"""
    result = await db.execute(
        select(Exam).where(
            and_(
                Exam.id == exam_id,
                Exam.tutor_id == tutor_id
            )
        )
    )
    return result.scalar_one_or_none()


async def get_exams(
        db: AsyncSession,
        tutor_id: int,
        student_id: Optional[int] = None,
        exam_type: Optional[ExamType] = None,
        subject: Optional[str] = None,
        discipline: Optional[str] = None,
        period: Optional[str] = None,
        date: Optional[datetime] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 100
) -> Sequence[Exam]:
    """Получить экзамены с фильтрами"""

    conditions = [Exam.tutor_id == tutor_id]

    if student_id:
        conditions.append(Exam.student_id == student_id)

    if exam_type:
        conditions.append(Exam.exam_type == exam_type)

    if subject:
        conditions.append(Exam.subject == subject)

    if discipline:
        conditions.append(Exam.discipline.ilike(f"%{discipline}%"))

    # Фильтры по датам
    if period:
        current_date = date or datetime.now()
        date_range = get_date_range(period, current_date)
        if date_range:
            start, end = date_range
            conditions.append(Exam.date >= start)
            conditions.append(Exam.date < end)
    elif start_date and end_date:
        conditions.append(Exam.date >= start_date)
        conditions.append(Exam.date < end_date)
    elif start_date:
        conditions.append(Exam.date >= start_date)
    elif end_date:
        conditions.append(Exam.date < end_date)

    query = select(Exam).where(and_(*conditions))
    query = query.order_by(Exam.date.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()


async def create_exam(db: AsyncSession, exam_data: ExamCreate, tutor_id: int) -> Exam:
    """Создать экзамен"""
    # Ученик принадлежит пользователю
    student = await get_student(db, exam_data.student_id, tutor_id)
    if not student:
        raise StudentNotFoundError()

    # Занятие принадлежит пользователю
    if exam_data.lesson_id is not None:
        lesson = await get_lesson(db, exam_data.lesson_id, tutor_id)
        if not lesson:
            raise LessonNotFoundError()

    # Определяем max_score
    if exam_data.exam_type == ExamType.EGE:
        max_score = EGE_MAX_SCORE
    elif exam_data.exam_type == ExamType.OGE:
        max_score = OGE_MAX_SCORES[exam_data.subject]
    else:  # CUSTOM
        max_score = exam_data.max_score

    exam = Exam(
        tutor_id=tutor_id,
        student_id=exam_data.student_id,
        lesson_id=exam_data.lesson_id,
        exam_type=exam_data.exam_type,
        subject=exam_data.subject,
        discipline=exam_data.discipline,
        name=exam_data.name,
        max_score=max_score,
        score=exam_data.score,
        notes=exam_data.notes,
        date=exam_data.date or datetime.now()
    )
    db.add(exam)
    await db.flush()
    await db.refresh(exam)
    return exam


async def update_exam(
        db: AsyncSession,
        exam_id: int,
        tutor_id: int,
        exam_update: ExamUpdate
) -> Exam:
    """Обновить экзамен (только переданные поля)"""
    exam = await get_exam(db, exam_id, tutor_id)
    if not exam:
        raise ExamNotFoundError()

    update_data = exam_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(exam, field, value)

    # Пересчитываем max_score
    if exam.exam_type == ExamType.EGE:
        exam.max_score = EGE_MAX_SCORE
    elif exam.exam_type == ExamType.OGE:
        if exam.subject not in OGE_MAX_SCORES:
            raise InvalidSubjectForExamError()
        exam.max_score = OGE_MAX_SCORES[exam.subject]

    # Проверяем score <= max_score
    if exam.score is not None and exam.score > exam.max_score:
        raise InvalidScoreForExamError()

    await db.flush()
    await db.refresh(exam)
    return exam


async def delete_exam(db: AsyncSession, exam_id: int, tutor_id: int) -> None:
    """Удалить экзамен"""
    exam = await get_exam(db, exam_id, tutor_id)
    if not exam:
        raise ExamNotFoundError()

    await db.delete(exam)
    await db.flush()