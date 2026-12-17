from httpx import AsyncClient


# POST /students
async def test_create_student_full_success(
    auth_client: AsyncClient,
    create_group,
    create_student,
):
    """Создание ученика со всеми полями."""
    group = await create_group(auth_client, name="ЕГЭ математика", color="#FF5733")
    group_id = group["id"]

    data = await create_student(
        auth_client,
        first_name="Пётр",
        last_name="Петров",
        info="10 класс",
        group_ids=[group_id],
        color="#FF5733",
    )
    assert data["id"] is not None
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
    assert data["tutor_id"] == auth_client.user_id  # type: ignore[attr-defined]


async def test_create_student_minimal_success(auth_client: AsyncClient):
    """Создание ученика только с обязательными полями."""
    response = await auth_client.post(
        "/api/v1/students",
        json={"first_name": "Пётр", "last_name": "Петров"},
    )
    assert response.status_code == 201

    data = response.json()
    assert data["first_name"] == "Пётр"
    assert data["last_name"] == "Петров"
    assert data["info"] is None
    assert data["groups"] == []
    assert data["color"] is None
    assert data["balance"] == 0.0
    assert data["is_active"] is True
    assert data["tutor_id"] == auth_client.user_id  # type: ignore[attr-defined]


async def test_create_student_no_first_name(auth_client: AsyncClient):
    """Создание ученика без имени."""
    response = await auth_client.post(
        "/api/v1/students",
        json={"last_name": "Петров", "info": "10 класс", "color": "#FF5733"},
    )
    assert response.status_code == 422


async def test_create_student_no_last_name(auth_client: AsyncClient):
    """Создание ученика без фамилии."""
    response = await auth_client.post(
        "/api/v1/students",
        json={"first_name": "Пётр", "info": "10 класс", "color": "#FF5733"},
    )
    assert response.status_code == 422


async def test_create_student_no_auth(client: AsyncClient):
    """Создание ученика без токена."""
    response = await client.post(
        "/api/v1/students",
        json={"first_name": "Пётр", "last_name": "Петров"},
    )
    assert response.status_code == 401


# GET /students/{student_id}
async def test_get_student_success(auth_client: AsyncClient, create_student):
    """Получение своего ученика по id."""
    student = await create_student(
        auth_client,
        first_name="Пётр",
        last_name="Петров",
        info="10 класс",
    )
    student_id = student["id"]

    response = await auth_client.get(f"/api/v1/students/{student_id}")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == student_id
    assert data["first_name"] == "Пётр"
    assert data["last_name"] == "Петров"
    assert data["info"] == "10 класс"
    assert data["tutor_id"] == auth_client.user_id  # type: ignore[attr-defined]


async def test_get_student_not_found(auth_client: AsyncClient):
    """Получение несуществующего ученика по id."""
    response = await auth_client.get("/api/v1/students/999999")
    assert response.status_code == 404


async def test_get_student_not_yours(auth_client_factory, create_student):
    """Получение чужого ученика."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    student = await create_student(user1, first_name="Пётр", last_name="Петров")
    response = await user2.get(f"/api/v1/students/{student['id']}")
    assert response.status_code == 404


async def test_get_student_no_auth(client: AsyncClient):
    response = await client.get("/api/v1/students/1")
    assert response.status_code == 401


# GET /students
async def test_get_students_success(auth_client: AsyncClient, create_student):
    """Успешное получение списка учеников."""
    await create_student(auth_client, first_name="Пётр", last_name="Петров")
    await create_student(auth_client, first_name="Иван", last_name="Иванов")
    await create_student(auth_client, first_name="Савелий", last_name="Савельев")

    response = await auth_client.get("/api/v1/students")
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
    assert all(s["tutor_id"] == auth_client.user_id for s in data)  # type: ignore[attr-defined]


async def test_get_students_invalid_skip(auth_client: AsyncClient):
    """skip < 0 → 422."""
    response = await auth_client.get("/api/v1/students?skip=-1")
    assert response.status_code == 422


async def test_get_students_invalid_limit_too_small(auth_client: AsyncClient):
    """limit < 1 → 422."""
    response = await auth_client.get("/api/v1/students?limit=0")
    assert response.status_code == 422


async def test_get_students_invalid_limit_too_big(auth_client: AsyncClient):
    """limit > 1000 → 422."""
    response = await auth_client.get("/api/v1/students?limit=1001")
    assert response.status_code == 422


async def test_get_students_invalid_skip_type(auth_client: AsyncClient):
    """skip не число → 422."""
    response = await auth_client.get("/api/v1/students?skip=abc")
    assert response.status_code == 422


async def test_get_students_no_auth(client: AsyncClient):
    """Получение списка учеников без auth."""
    response = await client.get("/api/v1/students")
    assert response.status_code == 401


# PUT /students/{student_id}
async def test_put_student_success(auth_client: AsyncClient, create_student):
    """Обновление своего ученика."""
    student = await create_student(
        auth_client,
        first_name="Пётр",
        last_name="Петров",
        info="10 класс",
        color="#FF5733",
    )
    student_id = student["id"]

    response = await auth_client.put(
        f"/api/v1/students/{student_id}",
        json={"first_name": "Иван", "info": "11 класс"},
    )
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == student_id
    assert data["first_name"] == "Иван"
    assert data["last_name"] == "Петров"
    assert data["info"] == "11 класс"
    assert data["color"] == "#FF5733"
    assert data["tutor_id"] == auth_client.user_id  # type: ignore[attr-defined]


async def test_put_student_not_found(auth_client: AsyncClient):
    """PUT несуществующего ученика → 404."""
    response = await auth_client.put(
        "/api/v1/students/999999",
        json={"first_name": "Иван"},
    )
    assert response.status_code == 404


async def test_put_student_not_yours(auth_client_factory, create_student):
    """PUT чужого ученика → 404."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    student = await create_student(user1, first_name="Пётр", last_name="Петров")
    student_id = student["id"]

    response = await user2.put(
        f"/api/v1/students/{student_id}",
        json={"first_name": "Взлом"},
    )
    assert response.status_code == 404

    check = await user1.get(f"/api/v1/students/{student_id}")
    assert check.json()["first_name"] == "Пётр"


async def test_put_student_empty_name(auth_client: AsyncClient, create_student):
    student = await create_student(auth_client, first_name="Пётр", last_name="Петров")
    response = await auth_client.put(
        f"/api/v1/students/{student['id']}",
        json={"first_name": ""},
    )
    assert response.status_code == 422


async def test_put_student_invalid_color(auth_client: AsyncClient, create_student):
    student = await create_student(auth_client, first_name="Пётр", last_name="Петров")
    response = await auth_client.put(
        f"/api/v1/students/{student['id']}",
        json={"color": "red"},
    )
    assert response.status_code == 422


async def test_put_student_no_auth(client: AsyncClient):
    """PUT без токена → 401."""
    response = await client.put("/api/v1/students/1", json={"first_name": "Иван"})
    assert response.status_code == 401


# DELETE /students/{student_id}
async def test_delete_student_success(auth_client: AsyncClient, create_student):
    """Удаление своего ученика → 204, потом 404."""
    student = await create_student(auth_client, first_name="Пётр", last_name="Петров")
    student_id = student["id"]

    response = await auth_client.delete(f"/api/v1/students/{student_id}")
    assert response.status_code == 204

    check = await auth_client.get(f"/api/v1/students/{student_id}")
    assert check.status_code == 404


async def test_delete_student_not_found(auth_client: AsyncClient):
    """DELETE несуществующего ученика → 404."""
    response = await auth_client.delete("/api/v1/students/999999")
    assert response.status_code == 404


async def test_delete_student_not_yours(auth_client_factory, create_student):
    """DELETE чужого ученика → 404."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    student = await create_student(user1, first_name="Пётр", last_name="Петров")
    student_id = student["id"]

    response = await user2.delete(f"/api/v1/students/{student_id}")
    assert response.status_code == 404

    check = await user1.get(f"/api/v1/students/{student_id}")
    assert check.status_code == 200


async def test_delete_student_no_auth(client: AsyncClient):
    """DELETE без токена → 401."""
    response = await client.delete("/api/v1/students/1")
    assert response.status_code == 401


# GET /students/{student_id}/lessons
async def test_get_student_lessons_success_with_data(
    auth_client: AsyncClient,
    create_student,
):
    """Занятия ученика — есть одно."""
    student = await create_student(auth_client, first_name="Пётр", last_name="Петров")
    student_id = student["id"]

    lesson_response = await auth_client.post(
        "/api/v1/lessons",
        json={
            "student_id": student_id,
            "start_time": "2026-09-15T10:00:00Z",
            "price": 1500.0,
        },
    )
    assert lesson_response.status_code == 201
    lesson_id = lesson_response.json()["id"]

    response = await auth_client.get(f"/api/v1/students/{student_id}/lessons")
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == lesson_id
    assert data[0]["student_id"] == student_id
    assert data[0]["price"] == 1500.0


async def test_get_student_lessons_success_empty(
    auth_client: AsyncClient,
    create_student,
):
    """Студент есть, занятий нет → []."""
    student = await create_student(auth_client, first_name="Пётр", last_name="Петров")
    response = await auth_client.get(f"/api/v1/students/{student['id']}/lessons")
    assert response.status_code == 200
    assert response.json() == []


async def test_get_student_lessons_not_found(auth_client: AsyncClient):
    """GET занятий несуществующего студента → 404."""
    response = await auth_client.get("/api/v1/students/999999/lessons")
    assert response.status_code == 404


async def test_get_student_lessons_not_yours(auth_client_factory, create_student):
    """GET занятий чужого студента → 404."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    student = await create_student(user1, first_name="Пётр", last_name="Петров")
    lesson_response = await user1.post(
        "/api/v1/lessons",
        json={
            "student_id": student["id"],
            "start_time": "2026-09-15T10:00:00Z",
            "price": 1500.0,
        },
    )
    assert lesson_response.status_code == 201

    response = await user2.get(f"/api/v1/students/{student['id']}/lessons")
    assert response.status_code == 404


async def test_get_student_lessons_no_auth(client: AsyncClient):
    """GET занятий без токена → 401."""
    response = await client.get("/api/v1/students/1/lessons")
    assert response.status_code == 401


# GET /students/{student_id}/statistics
async def test_get_student_statistics_success_with_data(
    auth_client: AsyncClient,
    create_student,
):
    """Статистика ученика с занятием."""
    student = await create_student(auth_client, first_name="Пётр", last_name="Петров")
    student_id = student["id"]

    lesson_response = await auth_client.post(
        "/api/v1/lessons",
        json={
            "student_id": student_id,
            "start_time": "2020-01-01T10:00:00Z",
            "price": 1500.0,
        },
    )
    assert lesson_response.status_code == 201
    lesson_id = lesson_response.json()["id"]

    pay_response = await auth_client.post(f"/api/v1/lessons/{lesson_id}/pay")
    assert pay_response.status_code == 200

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


async def test_get_student_statistics_success_empty(
    auth_client: AsyncClient,
    create_student,
):
    """Статистика студента без занятий → все нули."""
    student = await create_student(auth_client, first_name="Пётр", last_name="Петров")
    response = await auth_client.get(f"/api/v1/students/{student['id']}/statistics")
    assert response.status_code == 200

    data = response.json()
    assert data["student_id"] == student["id"]
    assert data["total_lessons"] == 0
    assert data["paid_lessons"] == 0
    assert data["unpaid_lessons"] == 0
    assert data["total_paid"] == 0
    assert data["total_debt"] == 0
    assert data["future_income"] == 0


async def test_get_student_statistics_not_found(auth_client: AsyncClient):
    """Статистика несуществующего студента → 404."""
    response = await auth_client.get("/api/v1/students/999999/statistics")
    assert response.status_code == 404


async def test_get_student_statistics_not_yours(auth_client_factory, create_student):
    """Статистика чужого студента → 404."""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    student = await create_student(user1, first_name="Пётр", last_name="Петров")
    response = await user2.get(f"/api/v1/students/{student['id']}/statistics")
    assert response.status_code == 404


async def test_get_student_statistics_no_auth(client: AsyncClient):
    """Статистика без токена → 401."""
    response = await client.get("/api/v1/students/1/statistics")
    assert response.status_code == 401


# GET /students/statistics
async def test_get_students_statistics_success_with_data(
    auth_client: AsyncClient,
    create_student,
):
    """Статистика всех учеников — два студента, у одного занятие."""
    s1 = await create_student(auth_client, first_name="Пётр", last_name="Петров")
    s2 = await create_student(auth_client, first_name="Иван", last_name="Иванов")
    s1_id = s1["id"]
    s2_id = s2["id"]

    lesson_response = await auth_client.post(
        "/api/v1/lessons",
        json={
            "student_id": s1_id,
            "start_time": "2020-01-01T10:00:00Z",
            "price": 1500.0,
        },
    )
    assert lesson_response.status_code == 201
    lesson_id = lesson_response.json()["id"]

    pay_response = await auth_client.post(f"/api/v1/lessons/{lesson_id}/pay")
    assert pay_response.status_code == 200

    response = await auth_client.get("/api/v1/students/statistics")
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 2

    by_id = {s["student_id"]: s for s in data}

    assert by_id[s1_id]["full_name"] == "Пётр Петров"
    assert by_id[s1_id]["is_active"] is True
    assert by_id[s1_id]["total_lessons"] == 1
    assert by_id[s1_id]["paid_lessons"] == 1
    assert by_id[s1_id]["total_paid"] == 1500.0

    assert by_id[s2_id]["full_name"] == "Иван Иванов"
    assert by_id[s2_id]["total_lessons"] == 0
    assert by_id[s2_id]["total_paid"] == 0


async def test_get_students_statistics_success_empty(auth_client: AsyncClient):
    """Нет студентов → пустой список."""
    response = await auth_client.get("/api/v1/students/statistics")
    assert response.status_code == 200
    assert response.json() == []


async def test_get_students_statistics_no_auth(client: AsyncClient):
    """Статистика всех без токена → 401."""
    response = await client.get("/api/v1/students/statistics")
    assert response.status_code == 401