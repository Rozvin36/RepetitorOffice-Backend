from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.core.database import get_db
from app.main import app


async def test_health_ok(client: AsyncClient):
    """Проверка статуса приложения при живой БД."""
    response = await client.get("/health/")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "ok",
    }


async def test_health_db_unavailable(client: AsyncClient):
    """При ошибке подключения к БД эндпоинт должен вернуть 503."""
    broken_db = AsyncMock()
    broken_db.execute.side_effect = RuntimeError("DB connection lost")

    async def override_broken_db():
        yield broken_db

    app.dependency_overrides[get_db] = override_broken_db
    try:
        response = await client.get("/health/")
        assert response.status_code == 503
        assert response.json()["detail"] == "Database connection failed"
    finally:
        # Возвращаем фикстурную подмену из client, чтобы не сломать остальные тесты
        app.dependency_overrides.pop(get_db, None)