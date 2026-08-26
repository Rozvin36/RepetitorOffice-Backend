from pydantic import BaseModel
from typing import List
from app.schemas.student import StudentResponse


class GroupListResponse(BaseModel):
    """Список групп репетитора"""
    groups: List[str]


class GroupStudentsResponse(BaseModel):
    """Ученики в группе"""
    group_name: str
    students: List[StudentResponse]
    total: int