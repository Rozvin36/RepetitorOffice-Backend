import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.core.database import Base, get_db
from app.main import app

from app.models.user import User
from app.models.student import Student
from app.models.lesson import Lesson
from app.models.exam import Exam

TEST_DATABASE_URL = "postgresql+asyncpg://repetitor:repetitor_password@localhost:5433/repetitor_test"


@pytest.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    # Создать таблицы
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)  # на всякий случай
        await conn.run_sync(Base.metadata.create_all)

    yield engine  # ← отдаём движок тестам

    # Удалить таблицы после всех тестов
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()  # закрыть пул соединений

class FakeRedis:
    """Фейковый Redis. incr → 1, лимит не срабатывает."""

    async def incr(self, key: str) -> int:
        return 1

    async def expire(self, key: str, seconds: int) -> bool:
        return True

    async def get(self, key: str):
        return None

    async def delete(self, *keys):
        return 0

    async def aclose(self):
        pass


@pytest.fixture(autouse=True)
def fake_redis(monkeypatch):
    """Подменяет Redis на фейк во всех местах."""
    import app.core.redis_client as redis_module
    import app.core.rate_limiter as rate_limiter_module

    fake = FakeRedis()
    monkeypatch.setattr(redis_module, "r", fake)
    monkeypatch.setattr(rate_limiter_module, "r", fake)

    yield fake

@pytest.fixture
async def db(test_engine):
    session_maker = async_sessionmaker(test_engine, expire_on_commit=False)
    async with session_maker() as session:
        yield session


@pytest.fixture
async def client(db):
    # Подменяем зависимость get_db
    async def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    # Создаём клиент
    async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
    ) as ac:
        yield ac

    # Очищаем подмену
    app.dependency_overrides.clear()

@pytest.fixture
async def auth_client_factory(db):
    """
    Фабрика авторизованных клиентов.

    Использование:
        user1 = await auth_client_factory()
        user2 = await auth_client_factory()

    Каждый вызов создаёт нового юзера и возвращает отдельный AsyncClient
    с токеном в headers. Атрибут .user_id — id залогиненного юзера.

    Все клиенты автоматически закрываются после теста.
    """
    # Список всех созданных клиентов — чтобы потом закрыть их в конце
    clients: list[AsyncClient] = []

    # Override get_db: подменяем БД на тестовую сессию
    async def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    async def _make() -> AsyncClient:
        # Создаём НОВЫЙ AsyncClient — не переиспользуем общий client
        ac = AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        )
        # Входим в контекст вручную (не через async with),
        # чтобы клиент жил до конца теста, а не до конца блока
        await ac.__aenter__()

        # Уникальный email — чтобы не конфликтовать
        email = f"user_{uuid.uuid4().hex[:8]}@test.com"
        password = "12345678"

        # Регистрация
        await ac.post("/api/v1/auth/register", json={
            "email": email,
            "password": password,
            "first_name": "Иван",
            "last_name": "Иванов",
        })

        # Логин
        login = await ac.post("/api/v1/auth/login", json={
            "email": email,
            "password": password,
        })
        token = login.json()["access_token"]

        # Токен в headers клиента — дальше все запросы с ним
        ac.headers["Authorization"] = f"Bearer {token}"

        # id юзера — для проверок tutor_id
        me = await ac.get("/api/v1/auth/me")
        ac.user_id = me.json()["id"]

        # Сохраняем в список — закроем в конце
        clients.append(ac)
        return ac

    yield _make

    # Очистка после теста: закрыть ВСЕ созданные клиенты
    for ac in clients:
        await ac.__aexit__(None, None, None)

    # Очистить override
    app.dependency_overrides.pop(get_db, None)

@pytest.fixture
async def auth_client(auth_client_factory):
    """Один авторизованный клиент — сокращение для одного вызова фабрики."""
    yield await auth_client_factory()