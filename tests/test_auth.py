import pytest
from httpx import AsyncClient


def _register_payload(
    email: str = "user@test.com",
    password: str = "12345678",
    first_name: str = "Иван",
    last_name: str = "Иванов",
    privacy_consent: bool | None = True,
) -> dict:
    payload: dict = {
        "email": email,
        "password": password,
        "first_name": first_name,
        "last_name": last_name,
    }
    if privacy_consent is not None:
        payload["privacy_consent"] = privacy_consent
    return payload


# POST /auth/register
async def test_register_success(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json=_register_payload(email="success@test.com"),
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me.status_code == 200
    me_data = me.json()
    assert me_data["privacy_consent_at"] is not None
    assert me_data["privacy_policy_version"] == "1.0"


async def test_register_duplicate_email(client: AsyncClient):
    payload = _register_payload(email="duplicate@test.com")
    first = await client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 200

    second = await client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 409
    assert second.json()["detail"] == "Email already registered"


@pytest.mark.parametrize(
    "overrides, expected_field",
    [
        ({"email": "invalid"}, "email"),
        ({"first_name": ""}, "first_name"),
        ({"privacy_consent": None}, "privacy_consent"),
        ({"privacy_consent": False}, "privacy_consent"),
    ],
)
async def test_register_validation_errors(
    client: AsyncClient,
    overrides: dict,
    expected_field: str,
):
    payload = _register_payload(**overrides)
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(expected_field in err["loc"] for err in errors)


# POST /auth/login
async def test_login_success(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json=_register_payload(email="login@test.com"),
    )

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "login@test.com", "password": "12345678"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


async def test_login_wrong_password(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json=_register_payload(email="wrong_pass@test.com"),
    )

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "wrong_pass@test.com", "password": "wrong_password"},
    )
    assert response.status_code == 401


async def test_login_nonexistent_user(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "nonexistent@test.com", "password": "12345678"},
    )
    assert response.status_code == 401


# GET /auth/me
async def test_get_me_success(client: AsyncClient):
    reg_response = await client.post(
        "/api/v1/auth/register",
        json=_register_payload(email="get_me@test.com"),
    )
    token = reg_response.json()["access_token"]

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "get_me@test.com"
    assert data["first_name"] == "Иван"
    assert data["last_name"] == "Иванов"
    assert data["is_active"] is True


async def test_get_me_no_token(client: AsyncClient):
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


async def test_get_me_invalid_token(client: AsyncClient):
    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid"},
    )
    assert response.status_code == 401