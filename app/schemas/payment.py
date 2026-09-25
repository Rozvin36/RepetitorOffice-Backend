from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.user import SubscriptionType


class CheckoutRequest(BaseModel):
    subscription_type: SubscriptionType  # BASIC, PRO, ENTERPRISE


class CheckoutResponse(BaseModel):
    payment_id: int
    confirmation_url: str


class SubscriptionResponse(BaseModel):
    subscription_type: SubscriptionType
    subscription_expires_at: Optional[datetime]
    auto_renew: bool