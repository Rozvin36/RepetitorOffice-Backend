from httpx import AsyncClient


# POST /groups
async def test_create_group_success(auth_client: AsyncClient, create_group):
    data = await create_group(auth_client, name="ЕГЭ математика", color="#FF5733")
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"


async def test_create_group_no_color(auth_client: AsyncClient, create_group):
    data = await create_group(auth_client, name="ЕГЭ математика", color=None)
    assert "id" in data
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] is None


async def test_create_group_name_conflict(auth_client: AsyncClient, create_group):
    await create_group(auth_client, name="ЕГЭ математика", color="#FF5733")

    response = await auth_client.post(
        "/api/v1/groups",
        json={"name": "ЕГЭ математика", "color": "#FF5731"},
    )
    assert response.status_code == 409


async def test_create_group_name_conflict_different_tutors(
    auth_client_factory,
    create_group,
):
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    group1 = await create_group(user1, name="ЕГЭ математика", color="#FF5733")
    group2 = await create_group(user2, name="ЕГЭ математика", color="#FF5733")
    assert group1["id"] != group2["id"]


async def test_create_group_invalid_name(auth_client: AsyncClient):
    response = await auth_client.post("/api/v1/groups", json={"color": "#FF5733"})
    assert response.status_code == 422


async def test_create_group_invalid_color(auth_client: AsyncClient):
    response = await auth_client.post(
        "/api/v1/groups",
        json={"name": "ЕГЭ математика", "color": "#FG5733"},
    )
    assert response.status_code == 422


async def test_create_group_no_auth(client: AsyncClient):
    response = await client.post(
        "/api/v1/groups",
        json={"name": "ЕГЭ математика", "color": "#FF5733"},
    )
    assert response.status_code == 401


# GET /groups
async def test_get_groups_success(auth_client: AsyncClient, create_group):
    await create_group(auth_client, name="ЕГЭ математика", color="#FF5733")
    await create_group(auth_client, name="ЕГЭ физика", color="#3357FF")

    response = await auth_client.get("/api/v1/groups")
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 2
    assert {g["name"] for g in data} == {"ЕГЭ математика", "ЕГЭ физика"}


async def test_get_groups_empty(auth_client: AsyncClient):
    response = await auth_client.get("/api/v1/groups")
    assert response.status_code == 200
    assert response.json() == []


async def test_get_groups_no_auth(client: AsyncClient):
    response = await client.get("/api/v1/groups")
    assert response.status_code == 401


# GET /groups/{group_id}
async def test_get_group_success(auth_client: AsyncClient, create_group):
    group = await create_group(auth_client, name="ЕГЭ математика", color="#FF5733")

    response = await auth_client.get(f"/api/v1/groups/{group['id']}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == group["id"]
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#FF5733"


async def test_get_group_not_yours(auth_client_factory, create_group):
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    group = await create_group(user1, name="ЕГЭ математика")
    response = await user2.get(f"/api/v1/groups/{group['id']}")
    assert response.status_code == 404


async def test_get_group_no_auth(client: AsyncClient):
    response = await client.get("/api/v1/groups/2301")
    assert response.status_code == 401


# PUT /groups/{group_id}
async def test_put_group_full_payload_success(auth_client: AsyncClient, create_group):
    group = await create_group(auth_client, name="ЕГЭ математика", color="#FF5733")

    response = await auth_client.put(
        f"/api/v1/groups/{group['id']}",
        json={"name": "ЕГЭ математика (профиль)", "color": "#3357FF"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == group["id"]
    assert data["name"] == "ЕГЭ математика (профиль)"
    assert data["color"] == "#3357FF"


async def test_put_group_name_only_success(auth_client: AsyncClient, create_group):
    group = await create_group(auth_client, name="ЕГЭ математика", color="#FF5733")

    response = await auth_client.put(
        f"/api/v1/groups/{group['id']}",
        json={"name": "ЕГЭ математика (профиль)"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "ЕГЭ математика (профиль)"
    assert data["color"] == "#FF5733"


async def test_put_group_color_only_success(auth_client: AsyncClient, create_group):
    group = await create_group(auth_client, name="ЕГЭ математика", color="#FF5733")

    response = await auth_client.put(
        f"/api/v1/groups/{group['id']}",
        json={"color": "#3357FF"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "ЕГЭ математика"
    assert data["color"] == "#3357FF"


async def test_put_group_not_yours(auth_client_factory, create_group):
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    group = await create_group(user1, name="ЕГЭ математика")
    response = await user2.put(
        f"/api/v1/groups/{group['id']}",
        json={"name": "ЕГЭ математика (профиль)", "color": "#3357FF"},
    )
    assert response.status_code == 404


async def test_put_group_name_conflict(auth_client: AsyncClient, create_group):
    group1 = await create_group(auth_client, name="ЕГЭ математика")
    await create_group(auth_client, name="ЕГЭ математика (профиль)")

    response = await auth_client.put(
        f"/api/v1/groups/{group1['id']}",
        json={"name": "ЕГЭ математика (профиль)", "color": "#3357FF"},
    )
    assert response.status_code == 409


async def test_put_group_name_conflict_different_tutors(
    auth_client_factory,
    create_group,
):
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    group1 = await create_group(user1, name="ЕГЭ математика")
    await create_group(user2, name="ЕГЭ математика (профиль)")

    response = await user1.put(
        f"/api/v1/groups/{group1['id']}",
        json={"name": "ЕГЭ математика (профиль)", "color": "#3357FF"},
    )
    assert response.status_code == 200
    assert response.json()["name"] == "ЕГЭ математика (профиль)"


async def test_put_group_no_auth(client: AsyncClient):
    response = await client.put("/api/v1/groups/2301")
    assert response.status_code == 401


# GET /groups/{group_id}/students
async def test_get_group_students_success(
    auth_client: AsyncClient,
    create_group,
    create_student,
):
    group = await create_group(auth_client, name="ЕГЭ математика")
    student = await create_student(auth_client)

    add_response = await auth_client.post(
        f"/api/v1/groups/{group['id']}/students",
        json={"student_id": student["id"]},
    )
    assert add_response.status_code in (200, 201)

    response = await auth_client.get(f"/api/v1/groups/{group['id']}/students")
    assert response.status_code == 200
    students = response.json()
    assert len(students) == 1
    assert students[0]["id"] == student["id"]


async def test_get_group_students_empty(auth_client: AsyncClient, create_group):
    group = await create_group(auth_client, name="ЕГЭ математика")
    response = await auth_client.get(f"/api/v1/groups/{group['id']}/students")
    assert response.status_code == 200
    assert response.json() == []


async def test_get_group_students_group_not_found(auth_client: AsyncClient):
    response = await auth_client.get("/api/v1/groups/999999/students")
    assert response.status_code == 404


async def test_get_group_students_group_not_yours(auth_client_factory, create_group):
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    group = await create_group(user1, name="ЕГЭ математика")
    response = await user2.get(f"/api/v1/groups/{group['id']}/students")
    assert response.status_code == 404


async def test_get_group_students_no_auth(client: AsyncClient):
    response = await client.get("/api/v1/groups/1/students")
    assert response.status_code == 401


# POST /groups/{group_id}/students
async def test_post_group_add_student_success(
    auth_client: AsyncClient,
    create_group,
    create_student,
):
    group = await create_group(auth_client, name="ЕГЭ математика")
    student = await create_student(auth_client)

    response = await auth_client.post(
        f"/api/v1/groups/{group['id']}/students",
        json={"student_id": student["id"]},
    )
    assert response.status_code in (200, 201)


async def test_post_group_add_student_conflict(
    auth_client: AsyncClient,
    create_group,
    create_student,
):
    group = await create_group(auth_client, name="ЕГЭ математика")
    student = await create_student(auth_client)

    first = await auth_client.post(
        f"/api/v1/groups/{group['id']}/students",
        json={"student_id": student["id"]},
    )
    assert first.status_code in (200, 201)

    second = await auth_client.post(
        f"/api/v1/groups/{group['id']}/students",
        json={"student_id": student["id"]},
    )
    assert second.status_code == 409


async def test_post_group_add_student_not_found(auth_client: AsyncClient, create_group):
    group = await create_group(auth_client, name="ЕГЭ математика")
    response = await auth_client.post(
        f"/api/v1/groups/{group['id']}/students",
        json={"student_id": 999999},
    )
    assert response.status_code == 404


async def test_post_group_add_student_not_yours(
    auth_client_factory,
    create_group,
    create_student,
):
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    group = await create_group(user1, name="ЕГЭ математика")
    student_of_user2 = await create_student(user2)

    response = await user1.post(
        f"/api/v1/groups/{group['id']}/students",
        json={"student_id": student_of_user2["id"]},
    )
    assert response.status_code == 404


async def test_post_group_not_found_add_student(
    auth_client: AsyncClient,
    create_student,
):
    student = await create_student(auth_client)
    response = await auth_client.post(
        "/api/v1/groups/999999/students",
        json={"student_id": student["id"]},
    )
    assert response.status_code == 404


async def test_post_group_not_yours_add_student(
    auth_client_factory,
    create_group,
    create_student,
):
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    group_of_user1 = await create_group(user1, name="ЕГЭ математика")
    student_of_user2 = await create_student(user2)

    response = await user2.post(
        f"/api/v1/groups/{group_of_user1['id']}/students",
        json={"student_id": student_of_user2["id"]},
    )
    assert response.status_code == 404


async def test_post_group_add_student_no_auth(client: AsyncClient):
    response = await client.post("/api/v1/groups/1/students", json={"student_id": 1})
    assert response.status_code == 401


# DELETE /groups/{group_id}/students/{student_id}
async def test_delete_group_student_success(
    auth_client: AsyncClient,
    create_group,
    create_student,
):
    group = await create_group(auth_client, name="ЕГЭ математика")
    student = await create_student(auth_client)

    await auth_client.post(
        f"/api/v1/groups/{group['id']}/students",
        json={"student_id": student["id"]},
    )

    response = await auth_client.delete(
        f"/api/v1/groups/{group['id']}/students/{student['id']}",
    )
    assert response.status_code in (200, 204)

    students_response = await auth_client.get(f"/api/v1/groups/{group['id']}/students")
    assert students_response.status_code == 200
    assert students_response.json() == []


async def test_delete_group_student_not_found(auth_client: AsyncClient, create_group):
    group = await create_group(auth_client, name="ЕГЭ математика")
    response = await auth_client.delete(f"/api/v1/groups/{group['id']}/students/999999")
    assert response.status_code == 404


async def test_delete_group_student_not_yours(
    auth_client_factory,
    create_group,
    create_student,
):
    user1 = await auth_client_factory()
    user2 = await auth_client_factory()

    group = await create_group(user1, name="ЕГЭ математика")
    student = await create_student(user1)
    await user1.post(
        f"/api/v1/groups/{group['id']}/students",
        json={"student_id": student["id"]},
    )

    response = await user2.delete(
        f"/api/v1/groups/{group['id']}/students/{student['id']}",
    )
    assert response.status_code == 404


async def test_delete_group_student_no_auth(client: AsyncClient):
    response = await client.delete("/api/v1/groups/1/students/1")
    assert response.status_code == 401