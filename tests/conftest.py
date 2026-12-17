import os
import uuid
from typing import AsyncGenerator, Awaitable, Callable

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core import rate_limiter
from app.core.database import Base, get_db
from app.main import app

# Импорт моделей нужен для регистрации в Base.metadata
from app.models.exam import Exam  # noqa: F401
from app.models.group import Group  # noqa: F401
from app.models.lesson import Lesson  # noqa: F401
from app.models.student import Student  # noqa: F401
from app.models.user import User  # noqa: F401

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://repetitor:repetitor_password@localhost:5433/repetitor_test",
)


@pytest.fixture(scope="session")
async def test_engine() -> AsyncGenerator[AsyncEngine, None]:
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Чистит in-memory бакеты rate limiter перед каждым тестом и после него."""
    rate_limiter._buckets.clear()
    yield
    rate_limiter._buckets.clear()


@pytest.fixture
async def db(test_engine: AsyncEngine) -> AsyncGenerator[AsyncSession, None]:
    session_maker = async_sessionmaker(test_engine, expire_on_commit=False)
    async with session_maker() as session:
        yield session

    # Очищаем все таблицы после каждого теста для полной изоляции
    async with test_engine.begin() as conn:
        table_names = [table.name for table in reversed(Base.metadata.sorted_tables)]
        if table_names:
            tables = ", ".join(f'"{name}"' for name in table_names)
            await conn.execute(text(f"TRUNCATE TABLE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture
async def client(db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def auth_client_factory(
    db: AsyncSession,
) -> AsyncGenerator[Callable[[], Awaitable[AsyncClient]], None]:
    """
    Фабрика авторизованных клиентов.
    Каждый вызов регистрирует нового пользователя, авторизует его
    и возвращает AsyncClient с заголовком Authorization и атрибутом .user_id.
    """
    clients: list[AsyncClient] = []

    async def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    async def _make() -> AsyncClient:
        ac = AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        )
        await ac.__aenter__()

        email = f"user_{uuid.uuid4().hex[:8]}@test.com"
        password = "TestPassword123"

        reg_response = await ac.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": password,
                "first_name": "Иван",
                "last_name": "Иванов",
                "privacy_consent": True,
            },
        )
        assert reg_response.status_code == 200, reg_response.text

        login_response = await ac.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert login_response.status_code == 200, login_response.text

        token = login_response.json()["access_token"]
        ac.headers["Authorization"] = f"Bearer {token}"

        me_response = await ac.get("/api/v1/auth/me")
        assert me_response.status_code == 200, me_response.text
        ac.user_id = me_response.json()["id"]  # type: ignore[attr-defined]

        clients.append(ac)
        return ac

    yield _make

    for ac in clients:
        await ac.__aexit__(None, None, None)

    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
async def auth_client(auth_client_factory) -> AsyncClient:
    """Один авторизованный клиент."""
    return await auth_client_factory()


@pytest.fixture
def create_group():
    """Хелпер для создания группы через API."""
    async def _create(
        client: AsyncClient,
        name: str = "ЕГЭ математика",
        color: str | None = "#FF5733",
    ) -> dict:
        payload: dict = {"name": name}
        if color is not None:
            payload["color"] = color
        response = await client.post("/api/v1/groups", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _create


@pytest.fixture
def create_student():
    """Хелпер для создания ученика через API."""
    async def _create(
        client: AsyncClient,
        first_name: str = "Пётр",
        last_name: str = "Петров",
        info: str = "10 класс",
        groups: list[str] | None = None,
        color: str = "#FF5733",
    ) -> dict:
        payload = {
            "first_name": first_name,
            "last_name": last_name,
            "info": info,
            "groups": groups or [],
            "color": color,
        }
        response = await client.post("/api/v1/students", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _create