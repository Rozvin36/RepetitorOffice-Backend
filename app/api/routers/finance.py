from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import datetime
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.schemas.finance import FinanceSummary, LessonsPaymentResponse, BalanceOperation, BalanceResponse
from app.crud import finance as crud_finance

router = APIRouter(prefix="/finance", tags=["finance"])


@router.get("/summary", response_model=FinanceSummary)
async def get_finance_summary(
    period: Optional[str] = Query(None, pattern="^(day|week|month)$"),
    date: Optional[datetime] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Сводка по финансам"""
    return await crud_finance.get_finance_summary(
        db=db,
        tutor_id=current_user.id,
        period=period,
        date=date,
        start_date=start_date,
        end_date=end_date
    )


@router.get("/lessons", response_model=LessonsPaymentResponse)
async def get_finance_lessons(
    status: str = Query("all", pattern="^(all|paid|unpaid)$"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    period: Optional[str] = Query(None, pattern="^(day|week|month)$"),
    date: Optional[datetime] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Занятия по статусу оплаты"""
    return await crud_finance.get_lessons_by_payment_status(
        db=db,
        tutor_id=current_user.id,
        status=status,
        skip=skip,
        limit=limit,
        period=period,
        date=date,
        start_date=start_date,
        end_date=end_date
    )

@router.post("/students/{student_id}/balance", response_model=BalanceResponse)
async def update_balance(
    student_id: int,
    operation: BalanceOperation,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Пополнить/списать баланс ученика"""
    result = await crud_finance.update_balance(
        db=db,
        student_id=student_id,
        tutor_id=current_user.id,
        amount=operation.amount
    )
    if not result:
        raise HTTPException(404, "Student not found")
    return result