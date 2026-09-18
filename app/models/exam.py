import enum
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class ExamType(str, enum.Enum):
    EGE = "егэ"
    OGE = "огэ"
    CUSTOM = "другое"


class Exam(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True, index=True)
    tutor_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True)
    lesson_id = Column(Integer, ForeignKey('lessons.id', ondelete='SET NULL'), nullable=True)

    exam_type = Column(
        Enum(ExamType, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    subject = Column(String(100), nullable=False)
    discipline = Column(String(100), nullable=True)
    name = Column(String(100), nullable=True)
    max_score = Column(Integer, nullable=False)
    score = Column(Integer, nullable=True)  # null = запланирован

    date = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    notes = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    tutor = relationship("User", back_populates="exams")
    student = relationship("Student", back_populates="exams")
    lesson = relationship("Lesson", back_populates="exams")