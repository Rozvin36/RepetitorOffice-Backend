

#register
async def test_register_success(client):
    payload = {
    "email": "success@test.com",
    "password": "12345678",
    "first_name": "Иван",
    "last_name": "Иванов"
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert 'access_token' in data
    assert data["token_type"] == "bearer"

async def test_register_duplicate_email(client):
    payload = {
        "email": "duplicate@test.com",
        "password": "12345678",
        "first_name": "Иван",
        "last_name": "Иванов"
    }
    await client.post("/api/v1/auth/register", json=payload)
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"

async def test_register_invalid_email(client):
    payload = {
        "email": "invalid",
        "password": "12345678",
        "first_name": "Иван",
        "last_name": "Иванов"
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422

async def test_register_empty_first_name(client):
    payload = {
        "email": "empty_name@test.com",
        "password": "12345678",
        "first_name": "",
        "last_name": "Иванов"
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any("first_name" in err["loc"] for err in errors)

#login
async def test_login_success(client):
    register_payload = {
        "email": "login@test.com",
        "password": "12345678",
        "first_name": "Иван",
        "last_name": "Иванов"
    }
    await client.post("/api/v1/auth/register", json=register_payload)

    payload = {
    "email": "login@test.com",
    "password": "12345678"
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert 'access_token' in data
    assert data["token_type"] == "bearer"

async def test_login_wrong_password(client):
    register_payload = {
        "email": "wrong_pass@test.com",
        "password": "12345678",
        "first_name": "Иван",
        "last_name": "Иванов"
    }
    await client.post("/api/v1/auth/register", json=register_payload)

    payload = {
        "email": "wrong_pass@test.com",
        "password": "1234567890"
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401

async def test_login_nonexistent_user(client):
    payload = {
        "email": "nonexistent@test.com",
        "password": "1234567890"
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401

#me
async def test_get_me_success(client):
    payload = {
        "email": "get_me@test.com",
        "password": "12345678",
        "first_name": "Иван",
        "last_name": "Иванов"
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert 'access_token' in data
    assert data["token_type"] == "bearer"
    token = data["access_token"]

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200

    data = response.json()
    assert data["email"] == "get_me@test.com"
    assert data.get('first_name')
    assert data.get('last_name')
    assert data.get('is_active')

async def test_get_me_no_token(client):
    response = await client.get(
        "/api/v1/auth/me"
    )
    assert response.status_code == 401

async def test_get_me_invalid_token(client):
    token = "invalid"
    response = await client.get(
        "/api/v1/auth/me",
        headers = {"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 401

