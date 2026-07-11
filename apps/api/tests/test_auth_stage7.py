from fastapi.testclient import TestClient

from app.auth.store import login_attempts, users
from app.main import app

client = TestClient(app)


def register_or_login(email: str, password: str = "Strong123", full_name: str = "Test User") -> dict:
    response = client.post("/auth/register", json={"email": email, "password": password, "full_name": full_name})
    if response.status_code == 409:
        response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code in {200, 201}
    return response.json()


def test_register_login_me_refresh_and_password_change() -> None:
    login_attempts.clear()
    email = "stage7@example.com"
    registered = client.post("/auth/register", json={"email": email, "password": "Strong123", "full_name": "Stage Seven"})
    assert registered.status_code == 201
    tokens = registered.json()
    assert tokens["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == email

    refreshed = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200

    changed = client.post(
        "/auth/change-password",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
        json={"current_password": "Strong123", "new_password": "NewStrong123"},
    )
    assert changed.status_code == 200
    login = client.post("/auth/login", json={"email": email, "password": "NewStrong123"})
    assert login.status_code == 200


def test_invalid_login_message_does_not_leak_user_existence() -> None:
    response = client.post("/auth/login", json={"email": "nobody@example.com", "password": "wrong"})
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Email veya şifre hatalı."


def test_protected_endpoint_requires_token() -> None:
    response = client.get("/auth/me")
    assert response.status_code == 401


def test_user_data_isolation_for_watchlist() -> None:
    first = client.post("/auth/register", json={"email": "iso1@example.com", "password": "Strong123", "full_name": "Iso One"}).json()
    second = client.post("/auth/register", json={"email": "iso2@example.com", "password": "Strong123", "full_name": "Iso Two"}).json()
    client.post("/watchlist", headers={"Authorization": f"Bearer {first['access_token']}"}, json={"symbol": "THYAO", "note": "first", "favorite": True})
    first_list = client.get("/watchlist", headers={"Authorization": f"Bearer {first['access_token']}"}).json()
    second_list = client.get("/watchlist", headers={"Authorization": f"Bearer {second['access_token']}"}).json()
    assert any(item["symbol"] == "THYAO" for item in first_list)
    assert all(item["symbol"] != "THYAO" for item in second_list)


def test_admin_role_access() -> None:
    login_attempts.clear()
    user_login = register_or_login("regular-admin-test@example.com", full_name="Regular User")
    forbidden = client.get("/admin/users", headers={"Authorization": f"Bearer {user_login['access_token']}"})
    admin_login = register_or_login("admin-test@example.com", full_name="Admin User")
    users[admin_login["user"]["id"]]["role"] = "ADMIN"
    allowed = client.get("/admin/users", headers={"Authorization": f"Bearer {admin_login['access_token']}"})
    assert forbidden.status_code == 403
    assert allowed.status_code == 200


def test_auth_rate_limit() -> None:
    login_attempts.clear()
    statuses = [
        client.post("/auth/login", json={"email": "ratelimit@example.com", "password": "wrong"}).status_code
        for _ in range(6)
    ]
    assert statuses[-1] == 429
