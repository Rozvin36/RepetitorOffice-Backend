"""TODO: Переделать все к чертовой матери"""

from datetime import datetime

# POST /lessons
async def test_create_student_lesson_success(auth_client):
    payload_create_student = {
        "first_name": "Пётр",
        "last_name": "Петров",
        "info": "10 класс",
        "groups": ["ЕГЭ математика"],
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/students", json=payload_create_student)
    assert response.status_code == 201

    data = response.json()
    tutor_id = data["tutor_id"]
    assert tutor_id == auth_client.user_id
    student_id = data["id"]

    payload = {
        "student_id": student_id,
        "start_time": "2026-09-15T10:00:00Z",
        "end_time": "2026-09-15T11:00:00Z",
        "discipline": "Математика",
        "topic": "Производные",
        "homework": "§12",
        "homework_progress": {str(student_id): 50},
        "score": {str(student_id): "4"},
        "price": 1500.0
    }
    response = await auth_client.post("/api/v1/lessons", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["id"] is not None
    assert data["tutor_id"] == tutor_id
    assert data["student_id"] == student_id
    assert data["group_name"] is None
    assert datetime.fromisoformat(data["start_time"].replace("Z", "+00:00")) == datetime.fromisoformat(payload["start_time"].replace("Z", "+00:00"))
    assert datetime.fromisoformat(data["end_time"].replace("Z", "+00:00")) == datetime.fromisoformat(payload["end_time"].replace("Z", "+00:00"))
    assert data["discipline"] == payload["discipline"]
    assert data["topic"] == payload["topic"]
    assert data["homework"] == payload["homework"]
    assert data["homework_progress"] == payload["homework_progress"]
    assert data["score"] == payload["score"]
    assert data["price"] == payload["price"]
    assert data["is_paid"] is False
    assert data["is_cancelled"] is False

async def test_create_lesson_success_group(auth_client):
    """Создание группового занятия."""
    # 1. Создаём группу
    group_response = await auth_client.post("/api/v1/groups", json={
        "name": "ЕГЭ математика",
        "color": "#FF5733",
    })
    assert group_response.status_code == 201

    # 2. Создаём занятие для группы
    response = await auth_client.post("/api/v1/lessons", json={
        "group_name": "ЕГЭ математика",
        "start_time": "2026-09-15T10:00:00Z",
        "end_time": "2026-09-15T11:00:00Z",
        "discipline": "Математика",
        "price": 1500.0,
    })
    assert response.status_code == 201

    data = response.json()
    assert data["student_id"] is None
    assert data["group_name"] == "ЕГЭ математика"
    assert data["tutor_id"] == auth_client.user_id
    assert data["price"] == 1500.0

async def test_create_lesson_invalid_student(auth_client):
    """Несуществующий student_id → 404."""
    response = await auth_client.post("/api/v1/lessons", json={
        "student_id": 999999,
        "start_time": "2026-09-15T10:00:00Z",
        "price": 1500.0,
    })
    assert response.status_code == 404

async def test_create_lesson_invalid_group(auth_client):
    """Несуществующая группа → 404."""
    response = await auth_client.post("/api/v1/lessons", json={
        "group_name": "Несуществующая",
        "start_time": "2026-09-15T10:00:00Z",
        "price": 1500.0,
    })
    assert response.status_code == 404

async def test_create_lesson_invalid_body(auth_client):
    """Ни student_id, ни group_name → 422."""
    response = await auth_client.post("/api/v1/lessons", json={
        "start_time": "2026-09-15T10:00:00Z",
        "price": 1500.0,
    })
    assert response.status_code == 422

async def test_create_lesson_both_targets(auth_client):
    """student_id и group_name одновременно → 422."""
    # Нужен созданный студент
    student_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    student_id = student_response.json()["id"]

    # И созданная группа
    await auth_client.post("/api/v1/groups", json={"name": "Группа"})

    response = await auth_client.post("/api/v1/lessons", json={
        "student_id": student_id,
        "group_name": "Группа",
        "start_time": "2026-09-15T10:00:00Z",
    })
    assert response.status_code == 422

async def test_create_lesson_overlap(auth_client):
    """Пересечение занятий → 409."""
    # 1. Создаём студента
    student_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    student_id = student_response.json()["id"]

    # 2. Первое занятие
    response1 = await auth_client.post("/api/v1/lessons", json={
        "student_id": student_id,
        "start_time": "2026-09-15T10:00:00Z",
        "end_time": "2026-09-15T11:00:00Z",
        "price": 1500.0,
    })
    assert response1.status_code == 201

    # 3. Второе занятие на то же время
    response2 = await auth_client.post("/api/v1/lessons", json={
        "student_id": student_id,
        "start_time": "2026-09-15T10:00:00Z",
        "end_time": "2026-09-15T11:00:00Z",
        "price": 1000.0,
    })
    assert response2.status_code == 409

async def test_create_lesson_partial_overlap(auth_client):
    """Пересечение занятий → 409."""
    # 1. Создаём студента
    student_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    student_id = student_response.json()["id"]

    # 2. Первое занятие
    response1 = await auth_client.post("/api/v1/lessons", json={
        "student_id": student_id,
        "start_time": "2026-09-15T10:00:00Z",
        "end_time": "2026-09-15T11:00:00Z",
        "price": 1500.0,
    })
    assert response1.status_code == 201

    # 3. Второе занятие на то же время
    response2 = await auth_client.post("/api/v1/lessons", json={
        "student_id": student_id,
        "start_time": "2026-09-15T10:30:00Z",
        "end_time": "2026-09-15T11:30:00Z",
    })
    assert response2.status_code == 409

async def test_create_lesson_no_auth(client):
    """POST без токена → 401."""
    response = await client.post("/api/v1/lessons", json={
        "student_id": 1,
        "start_time": "2026-09-15T10:00:00Z",
    })
    assert response.status_code == 401


# GET /lessons/{id}
async def test_get_student_lesson_success(auth_client):
    """GET индивидуального занятия."""
    # 1. Создаём студента
    student_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    student_id = student_response.json()["id"]

    # 2. Создаём занятие
    lesson_response = await auth_client.post("/api/v1/lessons", json={
        "student_id": student_id,
        "start_time": "2026-09-15T10:00:00Z",
        "price": 1500.0,
    })
    assert lesson_response.status_code == 201
    lesson_id = lesson_response.json()["id"]

    # 3. Получаем
    response = await auth_client.get(f"/api/v1/lessons/{lesson_id}")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == lesson_id
    assert data["student_id"] == student_id
    assert data["group_name"] is None
    assert data["price"] == 1500.0
    assert data["tutor_id"] == auth_client.user_id

async def test_get_group_lesson_success(auth_client):
    """GET группового занятия."""
    # 1. Создаём группу
    await auth_client.post("/api/v1/groups", json={"name": "ЕГЭ математика"})

    # 2. Создаём занятие
    lesson_response = await auth_client.post("/api/v1/lessons", json={
        "group_name": "ЕГЭ математика",
        "start_time": "2026-09-15T10:00:00Z",
        "price": 1500.0,
    })
    lesson_id = lesson_response.json()["id"]

    # 3. Получаем
    response = await auth_client.get(f"/api/v1/lessons/{lesson_id}")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == lesson_id
    assert data["student_id"] is None
    assert data["group_name"] == "ЕГЭ математика"

async def test_get_student_lesson_not_found(auth_client):
    """Несуществующий id → 404."""
    response = await auth_client.get("/api/v1/lessons/999999")
    assert response.status_code == 404

async def test_get_group_lesson_not_found(auth_client):
    """Несуществующий групповой id → 404."""
    response = await auth_client.get("/api/v1/lessons/999999")
    assert response.status_code == 404

async def test_get_student_lesson_not_yours(auth_client_factory):
    """GET чужого занятия → 404."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    # user1 создаёт студента + занятие
    student_response = await user1.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    student_id = student_response.json()["id"]

    lesson_response = await user1.post("/api/v1/lessons", json={
        "student_id": student_id,
        "start_time": "2026-09-15T10:00:00Z",
        "price": 1500.0,
    })
    lesson_id = lesson_response.json()["id"]

    # user2 пытается получить
    response = await user2.get(f"/api/v1/lessons/{lesson_id}")
    assert response.status_code == 404

async def test_get_group_lesson_not_yours(auth_client_factory):
    """GET чужого группового занятия → 404."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    # user1 создаёт группу + занятие
    await user1.post("/api/v1/groups", json={"name": "ЕГЭ математика"})

    lesson_response = await user1.post("/api/v1/lessons", json={
        "group_name": "ЕГЭ математика",
        "start_time": "2026-09-15T10:00:00Z",
        "price": 1500.0,
    })
    lesson_id = lesson_response.json()["id"]

    # user2 пытается получить
    response = await user2.get(f"/api/v1/lessons/{lesson_id}")
    assert response.status_code == 404

async def test_get_student_lesson_no_auth(client):
    """GET без токена → 401."""
    response = await client.get("/api/v1/lessons/1")
    assert response.status_code == 401


async def test_get_group_lesson_no_auth(client):
    """GET без токена → 401."""
    response = await client.get("/api/v1/lessons/1")
    assert response.status_code == 401


# PUT /lessons/{lesson_id}
async def test_put_student_lesson_success(auth_client):
    pass

async def test_put_group_lesson_success(auth_client):
    pass

async def test_put_student_lesson_not_found(auth_client):
    pass

async def test_put_group_lesson_not_found(auth_client):
    pass

async def test_put_student_lesson_not_yours(auth_client_factory):
    pass

async def test_put_group_lesson_not_yours(auth_client_factory):
    pass

async def test_put_group_lesson_add_student(auth_client):
    pass

async def test_put_student_lesson_add_group(auth_client):
    pass

async def test_put_student_lesson_no_auth(client):
    pass

async def test_put_group_student_no_auth(client):
    pass