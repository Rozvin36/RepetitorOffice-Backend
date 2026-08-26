from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime, CheckConstraint, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class Lesson(Base):
    """Занятие"""
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    tutor_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey('students.id', ondelete='CASCADE'), nullable=True, index=True)
    group_name = Column(String(100), nullable=True)  # для группового занятия

    start_time = Column(DateTime(timezone=True), nullable=False, index=True)
    end_time = Column(DateTime(timezone=True), nullable=True)

    is_cancelled = Column(Boolean, default=False, nullable=False)
    is_paid = Column(Boolean, default=False, nullable=False)

    discipline = Column(String(100), nullable=True)
    topic = Column(String(100), nullable=True)
    homework = Column(String(300), nullable=True)
    score = Column(String(50), nullable=True)
    price = Column(Float, default=0.0, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    tutor = relationship("User", back_populates="lessons")
    student = relationship("Student", back_populates="lessons")

    __table_args__ = (
        CheckConstraint('end_time IS NULL OR end_time > start_time', name='check_end_time_after_start'),
        # Обязательно одно из двух: student_id или group_name
        CheckConstraint(
            '(student_id IS NOT NULL AND group_name IS NULL) OR (student_id IS NULL AND group_name IS NOT NULL)',
            name='check_lesson_target'
        ),
        Index('ix_lessons_tutor_start', 'tutor_id', 'start_time'),
        Index('ix_lessons_student_start', 'student_id', 'start_time'),
        Index('ix_lessons_group_start', 'group_name', 'start_time'),
        Index('ix_lessons_tutor_paid', 'tutor_id', 'is_paid'),
    )