# POST /students
import uuid


async def test_create_student_full_success(auth_client):
    """Создание ученика со всеми полями."""
    payload = {
        "first_name": "Пётр",
        "last_name": "Петров",
        "info": "10 класс",
        "groups": ["ЕГЭ математика"],
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/students", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["first_name"] == "Пётр"
    assert data["last_name"] == "Петров"
    assert data["info"] == "10 класс"
    assert data["groups"] == ["ЕГЭ математика"]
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
        "groups": ["ЕГЭ математика"],
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/students", json=payload)
    assert response.status_code == 422

async def test_create_student_no_last_name(auth_client):
    """Создание ученика без фамилии."""
    payload = {
        "first_name": "Пётр",
        "info": "10 класс",
        "groups": ["ЕГЭ математика"],
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/students", json=payload)
    assert response.status_code == 422

async def test_create_student_auth(client):
    payload = {
        "first_name": "Пётр",
        "last_name": "Петров",
        "info": "10 класс",
        "groups": ["ЕГЭ математика"],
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

async def test_get_student_no_auth_no_student(client):
    """Получение ученика без auth."""
    response = await client.get("/api/v1/students/1")
    assert response.status_code == 401

async def test_get_student_no_auth(client):
    email = f"user_{uuid.uuid4().hex[:8]}@test.com"
    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "12345678",
        "first_name": "Иван",
        "last_name": "Иванов",
    })
    login = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "12345678",
    })
    token = login.json()["access_token"]

    # Создаём студента — с токеном в headers
    create_response = await client.post(
        "/api/v1/students",
        json={"first_name": "Пётр", "last_name": "Петров"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert create_response.status_code == 201
    student_id = create_response.json()["id"]

    # Убираем токен — теперь «без auth»
    client.headers.pop("Authorization", None)

    # Запрос без токена
    response = await client.get(f"/api/v1/students/{student_id}")
    assert response.status_code == 401

# GET /students
async def test_get_students_success(auth_client):
    """Успешное получение списка учеников."""
    payloads = \
    [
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

async def test_get_students_invalid_query(auth_client):
    """Получение списка учеников с неправильными query-параметрами."""
    pass

async def test_get_students_no_auth(client):
    """Получение списка учеников без auth."""
    response = await client.get("/api/v1/students")
    assert response.status_code == 401


# PUT /students/{student_id}
async def test_put_student_success(auth_client):
    pass

async def test_put_student_not_found(auth_client):
    pass

async def test_put_student_not_yours(client):
    pass

async def test_put_student_invalid_body(auth_client):
    pass

async def test_put_student_no_auth(client):
    pass


# DELETE /students/{student_id}
async def test_delete_student_success(auth_client):
    pass

async def test_delete_student_not_found(auth_client):
    pass

async def test_delete_student_not_yours(client):
    pass

async def test_delete_student_no_auth(client):
    pass


# GET /students/{student_id}/lessons
async def test_get_student_lessons_success_with_data(auth_client): # студент есть, есть занятие → [занятие]
    pass

async def test_get_student_lessons_success_empty(auth_client): # студент есть, занятий нет → []
    pass

async def test_get_student_lessons_not_found(auth_client):
    pass

async def test_get_student_lessons_not_yours(client):
    pass

async def test_get_student_lessons_no_auth(client):
    pass


# GET /students/{student_id}/statistics
async def test_get_student_statistics_success_with_data(auth_client):
    pass

async def test_get_student_statistics_success_empty(auth_client): # студент без занятий → нули
    pass

async def test_get_student_statistics_not_found(auth_client):
    pass

async def test_get_student_statistics_not_yours(client):
    pass

async def test_get_student_statistics_no_auth(client):
    pass


# GET /students/statistics
async def test_students_statistics_success_with_data(auth_client):
    pass

async def test_students_statistics_success_empty(auth_client):
    pass

async def test_students_statistics_no_auth(client):
    pass