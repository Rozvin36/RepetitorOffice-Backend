from sqlalchemy import (
    Column, Integer, String, Boolean, ForeignKey,
    DateTime, UniqueConstraint, Index, Table
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


student_groups = Table(
    "student_groups",
    Base.metadata,
    Column("student_id", ForeignKey("students.id", ondelete="CASCADE"), primary_key=True),
    Column("group_id", ForeignKey("groups.id", ondelete="CASCADE"), primary_key=True),
)


class Group(Base):
    """Группа учеников."""
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, index=True)
    tutor_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    name = Column(String(100), nullable=False)
    color = Column(String(7), nullable=True)  # HEX

    is_active = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    tutor = relationship("User", back_populates="groups")
    students = relationship("Student", secondary=student_groups, back_populates="groups")
    lessons = relationship("Lesson", back_populates="group")

    __table_args__ = (
        UniqueConstraint("tutor_id", "name", name="uq_groups_tutor_name"),
        Index("ix_groups_tutor_active", "tutor_id", "is_active"),
    )