from typing import Optional

from pydantic import BaseModel


class GroupShort(BaseModel):
    """Вложенное представление группы. Для LessonResponse, StudentResponse."""
    id: int
    name: str
    color: Optional[str] = None

    class Config:
        from_attributes = True


class StudentShort(BaseModel):
    """Краткое представление ученика. Для GroupStudentsResponse."""
    id: int
    first_name: str
    last_name: str
    color: Optional[str] = None

    class Config:
        from_attributes = True