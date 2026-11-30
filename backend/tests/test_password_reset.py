from unittest.mock import patch

import pytest


@pytest.mark.usefixtures("db_ready")
def test_admin_send_reset_and_consume_token(client):
    login = client.post("/api/auth/login", json={"email": "admin@as.com", "password": "User@123"})
    assert login.status_code == 200, login.text

    users = client.get("/api/users?search=staff@as.com")
    assert users.status_code == 200, users.text
    rows = users.json()["data"]["data"]
    staff = next((u for u in rows if u["email"] == "staff@as.com"), None)
    assert staff, "seed staff@as.com missing"

    captured: dict[str, str] = {}

    def fake_send(user, raw_token):
        captured["token"] = raw_token
        captured["email"] = user.email
        return True

    with patch("app.api.users_api.send_reset_email", side_effect=fake_send):
        sent = client.post(f"/api/users/{staff['id']}/send-password-reset")
    assert sent.status_code == 200, sent.text
    assert captured.get("email") == "staff@as.com"
    assert captured.get("token")

    client.post("/api/auth/logout")

    bad = client.post(
        "/api/auth/reset-password",
        json={"token": "not-a-real-token", "new_password": "User@999"},
    )
    assert bad.status_code == 400

    ok = client.post(
        "/api/auth/reset-password",
        json={"token": captured["token"], "new_password": "User@999"},
    )
    assert ok.status_code == 200, ok.text

    login_new = client.post("/api/auth/login", json={"email": "staff@as.com", "password": "User@999"})
    assert login_new.status_code == 200, login_new.text

    restore = client.post(
        "/api/auth/change-password",
        json={"current_password": "User@999", "new_password": "User@123"},
    )
    assert restore.status_code == 200, restore.text


@pytest.mark.usefixtures("db_ready")
def test_soft_deactivate_blocks_login(client):
    login = client.post("/api/auth/login", json={"email": "admin@as.com", "password": "User@123"})
    assert login.status_code == 200, login.text

    users = client.get("/api/users?search=staff@as.com")
    staff = next(u for u in users.json()["data"]["data"] if u["email"] == "staff@as.com")

    deact = client.patch(f"/api/users/{staff['id']}", json={"status": "INACTIVE"})
    assert deact.status_code == 200, deact.text
    assert deact.json()["data"]["status"] == "INACTIVE"

    client.post("/api/auth/logout")
    blocked = client.post("/api/auth/login", json={"email": "staff@as.com", "password": "User@123"})
    assert blocked.status_code == 403

    login = client.post("/api/auth/login", json={"email": "admin@as.com", "password": "User@123"})
    assert login.status_code == 200
    act = client.patch(f"/api/users/{staff['id']}", json={"status": "ACTIVE"})
    assert act.status_code == 200, act.text
