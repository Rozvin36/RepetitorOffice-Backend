from datetime import datetime

from httpx import AsyncClient


def _parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# POST /lessons
async def test_create_student_lesson_success(auth_client: AsyncClient, create_student):
    student = await create_student(
        auth_client,
        first_name="Пётр",
        last_name="Петров",
        info="10 класс",
        groups=["ЕГЭ математика"],
        color="#FF5733",
    )
    student_id = student["id"]

    payload = {
        "student_id": student_id,
        "start_time": "2026-09-15T10:00:00Z",
        "end_time": "2026-09-15T11:00:00Z",
        "discipline": "Математика",
        "topic": "Производные",
        "homework": "§12",
        "homework_progress": {str(student_id): 50},
        "score": {str(student_id): "4"},
        "price": 1500.0,
    }
    response = await auth_client.post("/api/v1/lessons", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["id"] is not None
    assert data["tutor_id"] == auth_client.user_id  # type: ignore[attr-defined]
    assert data["student_id"] == student_id
    assert data["group_name"] is None
    assert _parse_iso(data["start_time"]) == _parse_iso(payload["start_time"])
    assert _parse_iso(data["end_time"]) == _parse_iso(payload["end_time"])
    assert data["discipline"] == payload["discipline"]
    assert data["topic"] == payload["topic"]
    assert data["homework"] == payload["homework"]
    assert data["homework_progress"] == payload["homework_progress"]
    assert data["score"] == payload["score"]
    assert data["price"] == payload["price"]
    assert data["is_paid"] is False
    assert data["is_cancelled"] is False


async def test_create_lesson_success_group(auth_client: AsyncClient, create_group):
    await create_group(auth_client, name="ЕГЭ математика", color="#FF5733")

    response = await auth_client.post(
        "/api/v1/lessons",
        json={
            "group_name": "ЕГЭ математика",
            "start_time": "2026-09-15T10:00:00Z",
            "end_time": "2026-09-15T11:00:00Z",
            "discipline": "Математика",
            "price": 1500.0,
        },
    )
    assert response.status_code == 201

    data = response.json()
    assert data["student_id"] is None
    assert data["group_name"] == "ЕГЭ математика"
    assert data["tutor_id"] == auth_client.user_id  # type: ignore[attr-defined]
    assert data["price"] == 1500.0


async def test_create_lesson_invalid_student(auth_client: AsyncClient):
    response = await auth_client.post(
        "/api/v1/lessons",
        json={
            "student_id": 999999,
            "start_time": "2026-09-15T10:00:00Z",
            "price": 1500.0,
        },
    )
    assert response.status_code == 404


async def test_create_lesson_invalid_group(auth_client: AsyncClient):
    response = await auth_client.post(
        "/api/v1/lessons",
        json={
            "group_name": "Несуществующая",
            "start_time": "2026-09-15T10:00:00Z",
            "price": 1500.0,
        },
    )
    assert response.status_code == 404


async def test_create_lesson_no_auth(client: AsyncClient):
    response = await client.post(
        "/api/v1/lessons",
        json={
            "student_id": 1,
            "start_time": "2026-09-15T10:00:00Z",
            "price": 1500.0,
        },
    )
    assert response.status_code == 401