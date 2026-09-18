from datetime import datetime, timedelta
from typing import Optional


def get_date_range(period: str, date: datetime) -> Optional[tuple[datetime, datetime]]:
    """Вычисляет диапазон дат для периода. Возвращает None для неизвестного периода."""
    if period == "day":
        start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
    elif period == "week":
        start = date - timedelta(days=date.weekday())
        start = start.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=7)
    elif period == "month":
        start = date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1, day=1)
        else:
            end = start.replace(month=start.month + 1, day=1)
    else:
        return None
    return start, end