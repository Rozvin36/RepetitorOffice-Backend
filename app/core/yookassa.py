import uuid
import httpx
from app.core.config import settings

BASE_URL = "https://api.yookassa.ru/v3"


def _auth() -> tuple[str, str]:
    return (settings.YOOKASSA_SHOP_ID, settings.YOOKASSA_SECRET_KEY)


async def create_payment(
    amount: float,
    description: str,
    return_url: str,
    save_payment_method: bool,
    metadata: dict | None = None,
) -> dict:
    """Создать платёж с редиректом на оплату."""
    idempotence_key = str(uuid.uuid4())
    payload = {
        "amount": {"value": f"{amount:.2f}", "currency": "RUB"},
        "capture": True,
        "confirmation": {
            "type": "redirect",
            "return_url": return_url,
        },
        "description": description,
        "save_payment_method": save_payment_method,
        "metadata": metadata or {},
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{BASE_URL}/payments",
            auth=_auth(),
            headers={
                "Idempotence-Key": idempotence_key,
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()


async def create_recurring_payment(
    amount: float,
    description: str,
    payment_method_id: str,
    metadata: dict | None = None,
) -> dict:
    """Автоплатёж по сохранённой карте (без подтверждения)."""
    idempotence_key = str(uuid.uuid4())
    payload = {
        "amount": {"value": f"{amount:.2f}", "currency": "RUB"},
        "capture": True,
        "payment_method_id": payment_method_id,
        "description": description,
        "metadata": metadata or {},
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{BASE_URL}/payments",
            auth=_auth(),
            headers={
                "Idempotence-Key": idempotence_key,
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()