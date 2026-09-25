# POST /groups
async def test_create_group_success(auth_client):
    """Успешное создание группы"""
    payload = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

async def test_create_group_no_color(auth_client):
    """Создание группы без цвета"""
    payload = {
        "name": "ЕГЭ математика"
    }
    response = await auth_client.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] is None

async def test_create_group_name_conflict(auth_client):
    """Создание группы с таким же названием как у существующей, для одного репетитора"""
    payload_group1 = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload_group1)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

    payload_group2 = {
        "name": "ЕГЭ математика",
        "color": "#FF5731"
    }
    response = await auth_client.post("/api/v1/groups", json=payload_group2)
    assert response.status_code == 409

async def test_create_group_name_conflict_not_yours(auth_client_factory):
    """Создание группы с таким же названием как у существующей, для двух репетиторов"""
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    payload_group1 = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await user1.post("/api/v1/groups", json=payload_group1)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"


    payload_group2 = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await user2.post("/api/v1/groups", json=payload_group2)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

async def test_create_group_invalid_name(auth_client):
    """Создание группы без имени"""
    payload = {
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload)
    assert response.status_code == 422

async def test_create_group_invalid_color(auth_client):
    """Создание группы с некорректным цветом"""
    payload = {
        "name": "ЕГЭ математика",
        "color": "#FG5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload)
    assert response.status_code == 422

async def test_create_group_no_auth(client):
    """Создание группы без токена"""
    payload = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await client.post("/api/v1/groups", json=payload)
    assert response.status_code == 401

# GET /groups
async def test_get_groups_success(auth_client):
    """Успешное получение групп"""
    payload1 = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload1)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

    payload2 = {
        "name": "ЕГЭ физика",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload2)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ физика"
    assert data["color"] == "#FF5733"

    response = await auth_client.get("/api/v1/groups")
    assert response.status_code == 200

    data = response.json()
    assert "id" in data[0]
    assert data[0]["name"] == "ЕГЭ математика"
    assert data[0]["color"] == "#FF5733"
    assert "id" in data[1]
    assert data[1]["name"] == "ЕГЭ физика"
    assert data[1]["color"] == "#FF5733"

async def test_get_groups_no_groups(auth_client):
    response = await auth_client.get("/api/v1/groups")
    assert response.status_code == 200
    data = response.json()
    assert data == []

async def test_get_groups_no_auth(client):
    """Получение групп без токена"""
    response = await client.get("/api/v1/groups")
    assert response.status_code == 401

# GET /groups/{group_id}
async def test_get_group_success(auth_client):
    payload = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

    group_id = data["id"]
    response = await auth_client.get(f"/api/v1/groups/{group_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == group_id
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

async def test_get_group_not_yours(auth_client_factory):
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    payload = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await user1.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

    group_id = data["id"]
    response = await user2.get(f"/api/v1/groups/{group_id}")
    assert response.status_code == 404

async def test_get_group_no_auth(client):
    response = await client.get("/api/v1/groups/2301")
    assert response.status_code == 401

# PUT /groups/{group_id}
async def test_put_group_full_payload_success(auth_client):
    payload = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

    group_id = data["id"]
    put_payload = {
        "name": "ЕГЭ математика (профиль)",
        "color": "#3357FF"
    }
    response = await auth_client.put(f"/api/v1/groups/{group_id}", json=put_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == group_id
    assert data["name"] == "ЕГЭ математика (профиль)"
    assert data["color"] == "#3357FF"

async def test_put_group_name_success(auth_client):
    payload = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

    group_id = data["id"]
    put_payload = {
        "name": "ЕГЭ математика (профиль)"
    }
    response = await auth_client.put(f"/api/v1/groups/{group_id}", json=put_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == group_id
    assert data["name"] == "ЕГЭ математика (профиль)"
    assert data["color"] == "#FF5733"

async def test_put_group_color_success(auth_client):
    payload = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

    group_id = data["id"]
    put_payload = {
        "color": "#3357FF"
    }
    response = await auth_client.put(f"/api/v1/groups/{group_id}", json=put_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == group_id
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#3357FF"

async def test_put_group_not_yours(auth_client_factory):
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    payload = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await user1.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

    group_id = data["id"]

    put_payload = {
        "name": "ЕГЭ математика (профиль)",
        "color": "#3357FF"
    }
    response = await user2.put(f"/api/v1/groups/{group_id}", json=put_payload)
    assert response.status_code == 404

async def test_put_group_name_conflict(auth_client):
    payload = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await auth_client.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

    group_id = data["id"]

    payload = {
        "name": "ЕГЭ математика (профиль)",
        "color": "#3357FF"
    }
    response = await auth_client.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика (профиль)"
    assert data["color"] == "#3357FF"

    put_payload = {
        "name": "ЕГЭ математика (профиль)",
        "color": "#3357FF"
    }
    response = await auth_client.put(f"/api/v1/groups/{group_id}", json=put_payload)
    assert response.status_code == 409

async def test_put_group_name_conflict_not_yours(auth_client_factory):

    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    payload = {
        "name": "ЕГЭ математика",
        "color": "#FF5733"
    }
    response = await user1.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"

    group_id = data["id"]

    payload = {
        "name": "ЕГЭ математика (профиль)",
        "color": "#3357FF"
    }
    response = await user2.post("/api/v1/groups", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["name"] == "ЕГЭ математика (профиль)"
    assert data["color"] == "#3357FF"

    put_payload = {
        "name": "ЕГЭ математика (профиль)",
        "color": "#3357FF"
    }
    response = await user1.put(f"/api/v1/groups/{group_id}", json=put_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == group_id
    assert data["name"] == "ЕГЭ математика (профиль)"
    assert data["color"] == "#3357FF"

async def test_put_group_no_auth(client):
    response = await client.put("/api/v1/groups/2301")
    assert response.status_code == 401

# GET /groups/{group_id}/students
async def test_get_group_students_full_success(auth_client):
    pass

async def test_get_group_students_no_students(auth_client):
    pass

async def test_get_group_students_group_not_found(auth_client):
    pass

async def test_get_group_students_group_not_yours(auth_client_factory):
    pass

async def test_get_group_students_no_auth(client):
    pass

# POST /groups/{group_id}/students
def test_post_group_add_student_success(auth_client):
    pass

async def test_post_group_add_student_conflict(auth_client):
    pass

async def test_post_group_add_student_not_found(auth_client):
    pass

async def test_post_group_add_student_not_yours(auth_client_factory):
    pass

async def test_post_group_not_found_add_student(auth_client):
    pass

async def test_post_group_not_yours_add_student(auth_client_factory):
    pass

def test_post_group_add_student_no_auth(client):
    pass

# DELETE /groups/{group_id}/students/{student_id}
async def test_delete_group_student_success(auth_client):
    pass

async def test_delete_group_student_not_found(auth_client):
    pass

async def test_delete_group_student_not_yours(auth_client_factory):
    pass

async def test_delete_group_student_no_auth(client):
    pass

