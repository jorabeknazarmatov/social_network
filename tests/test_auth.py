from tests.conftest import register_user


def test_register_success(client):
    resp = register_user(client)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["email"] == "michael@example.com"
    assert body["username"] == "michael"
    assert body["is_verified"] is False
    assert "password" not in body
    assert "password_hash" not in body


def test_register_duplicate_email(client):
    assert register_user(client).status_code == 201
    # same email, different username
    resp = register_user(client, username="michael2")
    assert resp.status_code == 409


def test_register_duplicate_username(client):
    assert register_user(client).status_code == 201
    resp = register_user(client, email="other@example.com")
    assert resp.status_code == 409


def test_register_invalid_username(client):
    resp = register_user(client, username="ab")  # too short
    assert resp.status_code == 422


def test_login_success(client):
    register_user(client)
    resp = client.post(
        "/auth/login",
        json={"email": "michael@example.com", "password": "password123"},
    )
    assert resp.status_code == 200, resp.text
    assert "access_token" in resp.json()


def test_login_wrong_password(client):
    register_user(client)
    resp = client.post(
        "/auth/login",
        json={"email": "michael@example.com", "password": "wrong-password"},
    )
    assert resp.status_code == 401


def test_protected_endpoint_with_valid_token(client):
    register_user(client)
    token = client.post(
        "/auth/login",
        json={"email": "michael@example.com", "password": "password123"},
    ).json()["access_token"]

    resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["username"] == "michael"


def test_protected_endpoint_with_invalid_token(client):
    resp = client.get("/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401


def test_protected_endpoint_without_token(client):
    resp = client.get("/auth/me")
    assert resp.status_code == 403  # HTTPBearer rejects missing credentials
