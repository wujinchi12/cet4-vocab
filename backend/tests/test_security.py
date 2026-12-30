import asyncio
from types import SimpleNamespace

import pytest
from jose import jwt

from app.auth import ALGORITHM, SECRET_KEY, create_admin_token, decode_admin_token
from app.config import (
    InsecureConfigurationError,
    get_admin_key,
    get_secret_key,
)
from app.main import global_exception_handler

TEST_ADMIN_KEY = "pytest-only-admin-key-0123456789abcdef"


def _register_and_login(client, username="securityuser"):
    client.post("/api/auth/register", json={
        "username": username,
        "email": f"{username}@test.com",
        "password": "pass123",
    })
    resp = client.post("/api/auth/login", json={"username": username, "password": "pass123"})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_secret_key_missing_or_weak_is_rejected(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(InsecureConfigurationError):
        get_secret_key()

    monkeypatch.setenv("SECRET_KEY", "cet4-vocab-secret-key-change-in-production")
    with pytest.raises(InsecureConfigurationError):
        get_secret_key()

    monkeypatch.setenv("SECRET_KEY", "too-short")
    with pytest.raises(InsecureConfigurationError):
        get_secret_key()

    strong = "s" * 32
    monkeypatch.setenv("SECRET_KEY", strong)
    assert get_secret_key() == strong


def test_admin_key_missing_or_weak_is_disabled(monkeypatch):
    monkeypatch.delenv("ADMIN_KEY", raising=False)
    assert get_admin_key() is None

    monkeypatch.setenv("ADMIN_KEY", "admin-secret-change-me")
    assert get_admin_key() is None

    monkeypatch.setenv("ADMIN_KEY", "short")
    assert get_admin_key() is None

    strong = "a" * 24
    monkeypatch.setenv("ADMIN_KEY", strong)
    assert get_admin_key() == strong


def test_admin_routes_reject_missing_raw_and_user_tokens(client):
    assert client.get("/api/admin/users").status_code == 401
    # The old static ADMIN_KEY must no longer work directly on admin routes.
    raw = client.get("/api/admin/users", headers={"Authorization": f"Bearer {TEST_ADMIN_KEY}"})
    assert raw.status_code == 401

    user_token = _register_and_login(client)
    as_user = client.get("/api/admin/users", headers={"Authorization": f"Bearer {user_token}"})
    assert as_user.status_code == 401


def test_admin_session_exchange_and_use(client):
    wrong = client.post("/api/admin/session", headers={"X-Admin-Key": "wrong-key"})
    assert wrong.status_code == 403

    issued = client.post("/api/admin/session", headers={"X-Admin-Key": TEST_ADMIN_KEY})
    assert issued.status_code == 200
    data = issued.json()
    assert data["token_type"] == "bearer"
    assert 0 < data["expires_in"] <= 24 * 60 * 60

    admin_token = data["access_token"]
    claims = decode_admin_token(admin_token)
    assert claims["role"] == "admin"
    assert claims["type"] == "admin"
    assert claims["jti"]

    users = client.get("/api/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert users.status_code == 200
    assert "users" in users.json()

    # An admin token is not a normal user token.
    progress = client.get("/api/progress", headers={"Authorization": f"Bearer {admin_token}"})
    assert progress.status_code == 401


def test_expired_and_tampered_admin_tokens_are_rejected(client):
    expired, _ = create_admin_token(expires_minutes=-1)
    resp = client.get("/api/admin/users", headers={"Authorization": f"Bearer {expired}"})
    assert resp.status_code == 401

    tampered = jwt.encode(
        {"sub": "admin", "role": "admin", "type": "admin", "jti": "x", "iat": 1, "exp": 9999999999},
        "wrong-signing-key-0123456789abcdef",
        algorithm=ALGORITHM,
    )
    resp = client.get("/api/admin/users", headers={"Authorization": f"Bearer {tampered}"})
    assert resp.status_code == 401


def test_admin_session_disabled_when_admin_key_missing_or_default(client, monkeypatch):
    monkeypatch.delenv("ADMIN_KEY", raising=False)
    assert client.post("/api/admin/session", headers={"X-Admin-Key": "anything"}).status_code == 503

    monkeypatch.setenv("ADMIN_KEY", "admin-secret-change-me")
    assert client.post("/api/admin/session", headers={"X-Admin-Key": "admin-secret-change-me"}).status_code == 503


def test_exam_cleanup_requires_admin(client):
    assert client.post("/api/exam/cleanup").status_code == 401

    user_token = _register_and_login(client, "cleanupuser")
    as_user = client.post("/api/exam/cleanup", headers={"Authorization": f"Bearer {user_token}"})
    assert as_user.status_code == 401

    admin_token = client.post("/api/admin/session", headers={"X-Admin-Key": TEST_ADMIN_KEY}).json()["access_token"]
    as_admin = client.post("/api/exam/cleanup", headers={"Authorization": f"Bearer {admin_token}"})
    assert as_admin.status_code == 200
    assert "removed_duplicate_papers" in as_admin.json()


def test_global_exception_handler_does_not_leak_details():
    request = SimpleNamespace(method="GET", url=SimpleNamespace(path="/api/boom"))
    response = asyncio.run(global_exception_handler(request, RuntimeError("db-password-leaked")))
    body = response.body.decode("utf-8")
    assert response.status_code == 500
    assert "Internal server error" in body
    assert "db-password-leaked" not in body
    assert "Traceback" not in body
    assert "RuntimeError" not in body
