from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.rate_limiter import auth_rate_limit
from app.core.security import create_access_token
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserResponse
from app.crud import user as crud_user
from app.api.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, dependencies=[Depends(auth_rate_limit)])
async def register(
        request: RegisterRequest,
        db: AsyncSession = Depends(get_db)
):
    """Регистрация нового пользователя"""
    # Создаем пользователя
    user = await crud_user.create_user(db, request)

    # Создаем токен
    access_token = create_access_token(data={"sub": str(user.id)})

    return TokenResponse(access_token=access_token)


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(auth_rate_limit)])
async def login(
        request: LoginRequest,
        db: AsyncSession = Depends(get_db)
):
    """Вход в систему"""
    user = await crud_user.authenticate_user(db, request.email, request.password)
    access_token = create_access_token(data={"sub": str(user.id)})
    return TokenResponse(access_token=access_token)


@router.get("/me", response_model=UserResponse)
async def get_me(
        current_user: User = Depends(get_current_user)
):
    """Получить текущего пользователя"""
    return current_user