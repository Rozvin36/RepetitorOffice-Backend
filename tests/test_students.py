# POST /students
async def test_create_student_full_success(auth_client):
    """Создание ученика со всеми полями."""
    payload_post_group = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload_post_group)

    data = response.json()
    assert response.status_code == 201
    # assert data["id"] is not None
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"
    group_id = data["id"]

    payload = {
        "first_name": "Пётр",
        "last_name": "Петров",
        "info": "10 класс",
        "group_ids": [group_id],
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/students", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["first_name"] == "Пётр"
    assert data["last_name"] == "Петров"
    assert data["info"] == "10 класс"

    assert len(data["groups"]) == 1
    assert data["groups"][0]["id"] == group_id
    assert data["groups"][0]["name"] == "ЕГЭ математика"
    assert data["groups"][0]["color"] == "#FF5733"

    assert data["color"] == "#FF5733"
    assert data["balance"] == 0.0
    assert data["is_active"] is True
    assert data["tutor_id"] == auth_client.user_id

async def test_create_student_minimal_success(auth_client):
    """Создание ученика только с обязательными полями."""
    payload = {
        "first_name": "Пётр",
        "last_name": "Петров"
    }
    response = await auth_client.post("/api/v1/students", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["first_name"] == "Пётр"
    assert data["last_name"] == "Петров"
    assert data["info"] is None
    assert data["groups"] == []
    assert data["color"] is None
    assert data["balance"] == 0.0
    assert data["is_active"] is True
    assert data["tutor_id"] == auth_client.user_id

async def test_create_student_no_first_name(auth_client):
    """Создание ученика без имени."""
    payload = {
        "last_name": "Петров",
        "info": "10 класс",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/students", json=payload)
    assert response.status_code == 422

async def test_create_student_no_last_name(auth_client):
    """Создание ученика без фамилии."""
    payload = {
        "first_name": "Пётр",
        "info": "10 класс",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/students", json=payload)
    assert response.status_code == 422

async def test_create_student_auth(client):
    """Создание ученика без токена"""
    payload = {
        "first_name": "Пётр",
        "last_name": "Петров",
        "info": "10 класс",
        "color": "#FF5733"
    }
    response = await client.post("/api/v1/students", json=payload)
    assert response.status_code == 401


# GET /students/{student_id}
async def test_get_student_success(auth_client):
    """Получение своего ученика по id."""
    # 1. Создаём студента
    create_payload = {
        "first_name": "Пётр",
        "last_name": "Петров",
        "info": "10 класс",
    }
    create_response = await auth_client.post("/api/v1/students", json=create_payload)
    assert create_response.status_code == 201
    student_id = create_response.json()["id"]

    # 2. Получаем его по id
    response = await auth_client.get(f"/api/v1/students/{student_id}")
    assert response.status_code == 200

    # 3. Проверяем поля
    data = response.json()
    assert data["id"] == student_id
    assert data["first_name"] == "Пётр"
    assert data["last_name"] == "Петров"
    assert data["info"] == "10 класс"
    assert data["tutor_id"] == auth_client.user_id

async def test_get_student_not_found(auth_client):
    """Получение несуществующего ученика по id."""
    # 1. Придумываем id
    student_id = 999999

    # 2. Получаем не существующего ученика по id
    response = await auth_client.get(f"/api/v1/students/{student_id}")
    assert response.status_code == 404

async def test_get_student_not_yours(auth_client_factory):
    """Получение чужого ученика."""
    # Создаём двух пользователей с токенами
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    # user1 создаёт студента
    payload = {
        "first_name": "Пётр",
        "last_name": "Петров"
    }
    create_response = await user1.post("/api/v1/students", json=payload)
    assert create_response.status_code == 201

    # Получаем его id
    student_id = create_response.json()["id"]

    # Запрос чужого ученика
    get_response = await user2.get(f"/api/v1/students/{student_id}")
    assert get_response.status_code == 404

async def test_get_student_no_auth(client):
    response = await client.get("/api/v1/students/1")
    assert response.status_code == 401

# GET /students
async def test_get_students_success(auth_client):
    """Успешное получение списка учеников."""
    payloads = [
        {
            "first_name": "Пётр",
            "last_name": "Петров"
        },
        {
            "first_name": "Иван",
            "last_name": "Иванов"
        },
        {
            "first_name": "Савелий",
            "last_name": "Савельев"
        }
    ]
    for payload in payloads:
        response = await auth_client.post("/api/v1/students", json=payload)
        assert response.status_code == 201

    response = await auth_client.get(f"/api/v1/students")
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 3

    students_set = {(s["first_name"], s["last_name"]) for s in data}
    assert students_set == {
        ("Пётр", "Петров"),
        ("Иван", "Иванов"),
        ("Савелий", "Савельев"),
    }

    assert all(s["info"] is None for s in data)
    assert all(s["tutor_id"] == auth_client.user_id for s in data)

async def test_get_students_invalid_skip(auth_client):
    """skip < 0 → 422."""
    response = await auth_client.get("/api/v1/students?skip=-1")
    assert response.status_code == 422

async def test_get_students_invalid_limit_too_small(auth_client):
    """limit < 1 → 422."""
    response = await auth_client.get("/api/v1/students?limit=0")
    assert response.status_code == 422

async def test_get_students_invalid_limit_too_big(auth_client):
    """limit > 1000 → 422."""
    response = await auth_client.get("/api/v1/students?limit=1001")
    assert response.status_code == 422

async def test_get_students_invalid_skip_type(auth_client):
    """skip не число → 422."""
    response = await auth_client.get("/api/v1/students?skip=abc")
    assert response.status_code == 422

async def test_get_students_no_auth(client):
    """Получение списка учеников без auth."""
    response = await client.get("/api/v1/students")
    assert response.status_code == 401


# PUT /students/{student_id}
async def test_put_student_success(auth_client):
    """Обновление своего ученика."""
    # 1. Создаём студента
    create_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
        "info": "10 класс",
        "color": "#FF5733",
    })
    assert create_response.status_code == 201
    student_id = create_response.json()["id"]

    # 2. Обновляем
    response = await auth_client.put(f"/api/v1/students/{student_id}", json={
        "first_name": "Иван",
        "info": "11 класс",
    })
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == student_id
    assert data["first_name"] == "Иван"
    assert data["last_name"] == "Петров"        # ← не менялся
    assert data["info"] == "11 класс"
    assert data["color"] == "#FF5733"           # ← не менялся
    assert data["tutor_id"] == auth_client.user_id

async def test_put_student_not_found(auth_client):
    """PUT несуществующего ученика → 404."""
    response = await auth_client.put("/api/v1/students/999999", json={
        "first_name": "Иван",
    })
    assert response.status_code == 404

async def test_put_student_not_yours(auth_client_factory):
    """PUT чужого ученика → 404."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    # user1 создаёт студента
    create_response = await user1.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    assert create_response.status_code == 201
    student_id = create_response.json()["id"]

    # user2 пытается обновить
    response = await user2.put(f"/api/v1/students/{student_id}", json={
        "first_name": "Взлом",
    })
    assert response.status_code == 404

    check = await user1.get(f"/api/v1/students/{student_id}")
    assert check.json()["first_name"] == "Пётр"

async def test_put_student_empty_name(auth_client):
    # Создаём студента
    create_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    student_id = create_response.json()["id"]

    # Пустое имя
    response = await auth_client.put(f"/api/v1/students/{student_id}", json={
        "first_name": "",
    })
    assert response.status_code == 422

async def test_put_student_invalid_color(auth_client):
    # Создаём студента
    create_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    student_id = create_response.json()["id"]

    # Невалидный цвет
    response = await auth_client.put(f"/api/v1/students/{student_id}", json={
        "color": "red",
    })
    assert response.status_code == 422

async def test_put_student_no_auth(client):
    """PUT без токена → 401."""
    response = await client.put("/api/v1/students/1", json={
        "first_name": "Иван",
    })
    assert response.status_code == 401


# DELETE /students/{student_id}
async def test_delete_student_success(auth_client):
    """Удаление своего ученика → 204, потом 404."""
    # 1. Создаём студента
    create_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    assert create_response.status_code == 201
    student_id = create_response.json()["id"]

    # 2. Удаляем
    response = await auth_client.delete(f"/api/v1/students/{student_id}")
    assert response.status_code == 204

    # 3. Проверяем, что удалён
    check = await auth_client.get(f"/api/v1/students/{student_id}")
    assert check.status_code == 404

async def test_delete_student_not_found(auth_client):
    """DELETE несуществующего ученика → 404."""
    response = await auth_client.delete("/api/v1/students/999999")
    assert response.status_code == 404

async def test_delete_student_not_yours(auth_client_factory):
    """DELETE чужого ученика → 404."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    # user1 создаёт студента
    create_response = await user1.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    assert create_response.status_code == 201
    student_id = create_response.json()["id"]

    # user2 пытается удалить
    response = await user2.delete(f"/api/v1/students/{student_id}")
    assert response.status_code == 404

    # Проверяем, что студент НЕ удалён
    check = await user1.get(f"/api/v1/students/{student_id}")
    assert check.status_code == 200

async def test_delete_student_no_auth(client):
    """DELETE без токена → 401."""
    response = await client.delete("/api/v1/students/1")
    assert response.status_code == 401


# GET /students/{student_id}/lessons
async def test_get_student_lessons_success_with_data(auth_client):
    """Занятия ученика — есть одно."""
    # 1. Создаём студента
    student_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    assert student_response.status_code == 201
    student_id = student_response.json()["id"]

    # 2. Создаём занятие
    lesson_response = await auth_client.post("/api/v1/lessons", json={
        "student_id": student_id,
        "start_time": "2026-09-15T10:00:00Z",
        "price": 1500.0,
    })
    assert lesson_response.status_code == 201
    lesson_id = lesson_response.json()["id"]

    # 3. Получаем занятия ученика
    response = await auth_client.get(f"/api/v1/students/{student_id}/lessons")
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == lesson_id
    assert data[0]["student_id"] == student_id
    assert data[0]["price"] == 1500.0

async def test_get_student_lessons_success_empty(auth_client):
    """Студент есть, занятий нет → []."""
    # 1. Создаём студента
    student_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    assert student_response.status_code == 201
    student_id = student_response.json()["id"]

    # 2. Получаем занятия
    response = await auth_client.get(f"/api/v1/students/{student_id}/lessons")
    assert response.status_code == 200
    assert response.json() == []

async def test_get_student_lessons_not_found(auth_client):
    """GET занятий несуществующего студента → 404."""
    response = await auth_client.get("/api/v1/students/999999/lessons")
    assert response.status_code == 404

async def test_get_student_lessons_not_yours(auth_client_factory):
    """GET занятий чужого студента → 404."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    # user1 создаёт студента + занятие
    student_response = await user1.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    assert student_response.status_code == 201
    student_id = student_response.json()["id"]

    lesson_response = await user1.post("/api/v1/lessons", json={
        "student_id": student_id,
        "start_time": "2026-09-15T10:00:00Z",
        "price": 1500.0,
    })
    assert lesson_response.status_code == 201

    # user2 запрашивает занятия чужого студента
    response = await user2.get(f"/api/v1/students/{student_id}/lessons")
    assert response.status_code == 404

async def test_get_student_lessons_no_auth(client):
    """GET занятий без токена → 401."""
    response = await client.get("/api/v1/students/1/lessons")
    assert response.status_code == 401


# GET /students/{student_id}/statistics
async def test_get_student_statistics_success_with_data(auth_client):
    """Статистика ученика с занятием."""
    # 1. Создаём студента
    student_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    student_id = student_response.json()["id"]

    # 2. Создаём прошедшее занятие
    lesson_response = await auth_client.post("/api/v1/lessons", json={
        "student_id": student_id,
        "start_time": "2020-01-01T10:00:00Z",
        "price": 1500.0,
    })
    lesson_id = lesson_response.json()["id"]

    # 3. Отмечаем оплаченным
    pay_response = await auth_client.post(f"/api/v1/lessons/{lesson_id}/pay")
    assert pay_response.status_code == 200

    # 4. Получаем статистику
    response = await auth_client.get(f"/api/v1/students/{student_id}/statistics")
    assert response.status_code == 200

    data = response.json()
    assert data["student_id"] == student_id
    assert data["total_lessons"] == 1
    assert data["paid_lessons"] == 1
    assert data["unpaid_lessons"] == 0
    assert data["total_paid"] == 1500.0
    assert data["total_debt"] == 0
    assert data["future_income"] == 0

async def test_get_student_statistics_success_empty(auth_client):
    """Статистика студента без занятий → все нули."""
    # 1. Создаём студента
    student_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    student_id = student_response.json()["id"]

    # 2. Статистика
    response = await auth_client.get(f"/api/v1/students/{student_id}/statistics")
    assert response.status_code == 200

    data = response.json()
    assert data["student_id"] == student_id
    assert data["total_lessons"] == 0
    assert data["paid_lessons"] == 0
    assert data["unpaid_lessons"] == 0
    assert data["total_paid"] == 0
    assert data["total_debt"] == 0
    assert data["future_income"] == 0

async def test_get_student_statistics_not_found(auth_client):
    """Статистика несуществующего студента → 404."""
    response = await auth_client.get("/api/v1/students/999999/statistics")
    assert response.status_code == 404

async def test_get_student_statistics_not_yours(auth_client_factory):
    """Статистика чужого студента → 404."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    # user1 создаёт студента
    student_response = await user1.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    student_id = student_response.json()["id"]

    # user2 пытается получить статистику
    response = await user2.get(f"/api/v1/students/{student_id}/statistics")
    assert response.status_code == 404

async def test_get_student_statistics_no_auth(client):
    """Статистика без токена → 401."""
    response = await client.get("/api/v1/students/1/statistics")
    assert response.status_code == 401


# GET /students/statistics
async def test_get_students_statistics_success_with_data(auth_client):
    """Статистика всех учеников — два студента, у одного занятие."""
    # 1. Создаём двух студентов
    s1_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Пётр",
        "last_name": "Петров",
    })
    s1_id = s1_response.json()["id"]

    s2_response = await auth_client.post("/api/v1/students", json={
        "first_name": "Иван",
        "last_name": "Иванов",
    })
    s2_id = s2_response.json()["id"]

    # 2. Создаём оплаченное занятие для первого
    lesson_response = await auth_client.post("/api/v1/lessons", json={
        "student_id": s1_id,
        "start_time": "2020-01-01T10:00:00Z",
        "price": 1500.0,
    })
    lesson_id = lesson_response.json()["id"]
    await auth_client.post(f"/api/v1/lessons/{lesson_id}/pay")

    # 3. Получаем статистику
    response = await auth_client.get("/api/v1/students/statistics")
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 2

    # Ищем по student_id
    by_id = {s["student_id"]: s for s in data}

    assert by_id[s1_id]["full_name"] == "Пётр Петров"
    assert by_id[s1_id]["is_active"] is True
    assert by_id[s1_id]["total_lessons"] == 1
    assert by_id[s1_id]["paid_lessons"] == 1
    assert by_id[s1_id]["total_paid"] == 1500.0

    assert by_id[s2_id]["full_name"] == "Иван Иванов"
    assert by_id[s2_id]["total_lessons"] == 0
    assert by_id[s2_id]["total_paid"] == 0

async def test_get_students_statistics_success_empty(auth_client):
    """Нет студентов → пустой список."""
    response = await auth_client.get("/api/v1/students/statistics")
    assert response.status_code == 200
    assert response.json() == []

async def test_get_students_statistics_no_auth(client):
    """Статистика всех без токена → 401."""
    response = await client.get("/api/v1/students/statistics")
    assert response.status_code == 401