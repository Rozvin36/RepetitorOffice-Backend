import enum
from sqlalchemy import Column, Integer, String, BigInteger, Date, DateTime, Boolean, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class SubscriptionType(str, enum.Enum):
    FREE = "free"
    BASIC = "basic"
    PRO = "pro"
    EXTERNAL = "external"


class User(Base):
    """Репетитор"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)

    first_name = Column(String(100))
    last_name = Column(String(100))

    telegram_id = Column(BigInteger, unique=True, nullable=True)

    subscription_type = Column(
        Enum(SubscriptionType, values_callable=lambda e: [m.value for m in e]),
        default=SubscriptionType.FREE,
        nullable=False,
    )
    subscription_expires_at = Column(Date, nullable=True)

    privacy_consent_at = Column(DateTime(timezone=True), nullable=False)
    privacy_policy_version = Column(String(20), nullable=False)

    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    students = relationship("Student", back_populates="tutor", cascade="all, delete-orphan")
    groups = relationship("Group", back_populates="tutor", cascade="all, delete-orphan")
    lessons = relationship("Lesson", back_populates="tutor", cascade="all, delete-orphan")
    exams = relationship("Exam", back_populates="tutor", cascade="all, delete-orphan")