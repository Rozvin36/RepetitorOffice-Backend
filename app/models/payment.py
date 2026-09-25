import enum

from sqlalchemy import Column, Integer, Float, Enum, String, ForeignKey, DateTime, func

from app.core.database import Base
from app.models import SubscriptionType


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    CANCELED = "canceled"
    REFUNDED = "refunded"

class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    status = Column(
        Enum(PaymentStatus, values_callable=lambda e: [m.value for m in e]),
        default=PaymentStatus.PENDING,
        nullable=False,
    )
    payment_method_id = Column(String(255), nullable=True)  # ← токен карты от ЮKassa
    external_id = Column(String(255), nullable=True, index=True)  # ← id платежа в ЮKassa
    subscription_type = Column(
        Enum(SubscriptionType, values_callable=lambda e: [m.value for m in e]),
        nullable=False,
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    paid_at = Column(DateTime(timezone=True), nullable=True)