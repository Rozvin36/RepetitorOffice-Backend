from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import Optional
from collections import defaultdict

from sqlalchemy.orm import selectinload

from app.models.lesson import Lesson, ScoreType
from app.models.exam import Exam
from app.models.student import Student


# Маппинг Enum → число
SCORE_MAP = {
    ScoreType.ONE: 1,
    ScoreType.TWO: 2,
    ScoreType.THREE: 3,
    ScoreType.FOUR: 4,
    ScoreType.FIVE: 5,
}


async def get_student_stats(db: AsyncSession, student_id: int, tutor_id: int) -> Optional[dict]:
    """Получить полную статистику ученика"""

    # 1. Проверяем ученика
    student_result = await db.execute(
        select(Student)
        .options(selectinload(Student.groups))
        .where(
            and_(
                Student.id == student_id,
                Student.tutor_id == tutor_id
            )
        )
    )
    student = student_result.scalar_one_or_none()
    if not student:
        return None

    # 2. Все занятия ученика (по возрастанию даты)
    lessons_result = await db.execute(
        select(Lesson)
        .where(
            and_(
                Lesson.student_id == student_id,
                Lesson.tutor_id == tutor_id
            )
        )
        .order_by(Lesson.start_time.asc())
    )
    lessons = list(lessons_result.scalars().all())

    # 3. Все экзамены
    exams_result = await db.execute(
        select(Exam)
        .where(
            and_(
                Exam.student_id == student_id,
                Exam.tutor_id == tutor_id
            )
        )
        .order_by(Exam.date.asc())
    )
    exams = list(exams_result.scalars().all())

    # 4. Считаем всё
    overall = _calc_overall(lessons, student_id)
    homework = _calc_homework(lessons, student_id)
    scores = _calc_scores(lessons, student_id)

    # 5. Экзамены
    exams_data = [_exam_to_dict(e) for e in exams]

    # 6. Обновляем average_score и homework_completion_rate в overall
    overall["average_score"] = _calc_average_score(scores)
    overall["homework_completion_rate"] = homework["average_percent"]

    return {
        "student": {
            "id": student.id,
            "full_name": f"{student.first_name} {student.last_name}",
            "groups": student.groups or [],
            "balance": student.balance,
            "is_active": student.is_active,
        },
        "overall": overall,
        "homework": homework,
        "scores": scores,
        "exams": exams_data,
    }


def _calc_overall(lessons: list, student_id: int) -> dict:
    """Общая статистика"""
    total = len(lessons)
    completed = sum(1 for l in lessons if not l.is_cancelled)
    cancelled = sum(1 for l in lessons if l.is_cancelled)

    first_date = lessons[0].start_time if lessons else None
    last_date = lessons[-1].start_time if lessons else None

    return {
        "total_lessons": total,
        "completed_lessons": completed,
        "cancelled_lessons": cancelled,
        "average_score": None,  # заполним позже
        "homework_completion_rate": None,  # заполним позже
        "first_lesson_date": first_date,
        "last_lesson_date": last_date,
    }


def _calc_homework(lessons: list, student_id: int) -> dict:
    """Статистика по ДЗ"""
    sid = str(student_id)

    assigned = 0
    completed = 0
    partial = 0
    not_done = 0
    all_percents = []

    # Для группировки по месяцам
    by_month_data = defaultdict(list)

    for lesson in lessons:
        if lesson.is_cancelled:
            continue
        if not lesson.homework:
            continue

        progress = lesson.homework_progress or {}
        percent = progress.get(sid)

        if percent is None:
            continue

        assigned += 1
        all_percents.append(percent)

        if percent == 100:
            completed += 1
        elif percent == 0:
            not_done += 1
        else:
            partial += 1

        # Группировка по месяцам
        month_key = lesson.start_time.strftime("%Y-%m")
        by_month_data[month_key].append(percent)

    # Средний процент
    average_percent = None
    if all_percents:
        average_percent = round(sum(all_percents) / len(all_percents), 2)

    # По месяцам
    by_month = [
        {
            "month": month,
            "completion_rate": round(sum(percents) / len(percents), 2)
        }
        for month, percents in sorted(by_month_data.items())
    ]

    return {
        "assigned": assigned,
        "completed": completed,
        "partial": partial,
        "not_done": not_done,
        "average_percent": average_percent,
        "by_month": by_month,
    }


def _calc_scores(lessons: list, student_id: int) -> dict:
    """Статистика по оценкам"""
    sid = str(student_id)

    distribution = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
    by_topic_data = defaultdict(list)
    by_discipline_data = defaultdict(list)
    over_time = []

    for lesson in lessons:
        if lesson.is_cancelled:
            continue

        score_data = lesson.score or {}
        score_value = score_data.get(sid)
        if score_value is None:
            continue

        # Enum → int
        score_int = SCORE_MAP.get(ScoreType(score_value))
        if score_int is None:
            continue

        # Распределение
        distribution[str(score_int)] += 1

        # По темам
        if lesson.topic:
            by_topic_data[lesson.topic].append(score_int)

        # По дисциплинам
        if lesson.discipline:
            by_discipline_data[lesson.discipline].append(score_int)

        # По времени
        over_time.append({
            "date": lesson.start_time,
            "score": score_int,
            "topic": lesson.topic,
        })

    # По темам
    by_topic = [
        {
            "topic": topic,
            "average": round(sum(scores) / len(scores), 2),
            "count": len(scores),
        }
        for topic, scores in sorted(by_topic_data.items())
    ]

    # По дисциплинам
    by_discipline = [
        {
            "discipline": discipline,
            "average": round(sum(scores) / len(scores), 2),
            "count": len(scores),
        }
        for discipline, scores in sorted(by_discipline_data.items())
    ]

    return {
        "distribution": distribution,
        "by_topic": by_topic,
        "by_discipline": by_discipline,
        "over_time": over_time,
    }


def _calc_average_score(scores: dict) -> Optional[float]:
    """Средний балл из распределения"""
    distribution = scores["distribution"]
    total_count = sum(distribution.values())
    if total_count == 0:
        return None

    total_sum = sum(int(score) * count for score, count in distribution.items())
    return round(total_sum / total_count, 2)


def _exam_to_dict(exam: Exam) -> dict:
    """Преобразовать Exam в dict"""
    percent = None
    if exam.score is not None and exam.max_score:
        percent = round(exam.score / exam.max_score * 100, 2)

    return {
        "id": exam.id,
        "exam_type": exam.exam_type.value,
        "subject": exam.subject,
        "discipline": exam.discipline,
        "name": exam.name,
        "score": exam.score,
        "max_score": exam.max_score,
        "percent": percent,
        "date": exam.date,
        "notes": exam.notes,
    }