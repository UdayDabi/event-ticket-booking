"""Tests for registration, login and protected-route behaviour."""
import time

import jwt as pyjwt
import pytest
from fastapi import HTTPException

from app.config import ALGORITHM, SECRET_KEY
from app.deps import require_admin
from app.models import User

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
ME_URL = "/api/auth/me"


def valid_payload(**overrides):
    payload = {"name": "Asha", "email": "asha@example.com", "password": "secret123"}
    payload.update(overrides)
    return payload


def auth_header(client):
    client.post(REGISTER_URL, json=valid_payload())
    token = client.post(
        LOGIN_URL, json={"email": "asha@example.com", "password": "secret123"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


class TestRegister:
    def test_registers_new_user(self, client):
        res = client.post(REGISTER_URL, json=valid_payload())
        assert res.status_code == 201
        body = res.json()
        assert body["email"] == "asha@example.com"
        assert body["role"] == "user"
        assert "id" in body
        assert "password" not in body and "password_hash" not in body

    def test_password_is_stored_hashed(self, client, session_factory):
        client.post(REGISTER_URL, json=valid_payload())
        with session_factory() as db:
            user = db.query(User).one()
            assert user.password_hash != "secret123"

    def test_duplicate_email_is_rejected(self, client):
        client.post(REGISTER_URL, json=valid_payload())
        res = client.post(REGISTER_URL, json=valid_payload(name="Other"))
        assert res.status_code == 409
        assert "already" in res.json()["detail"].lower()

    def test_email_is_case_insensitive_for_duplicates(self, client):
        client.post(REGISTER_URL, json=valid_payload())
        res = client.post(REGISTER_URL, json=valid_payload(email="ASHA@example.com"))
        assert res.status_code == 409

    def test_invalid_email_is_rejected(self, client):
        res = client.post(REGISTER_URL, json=valid_payload(email="not-an-email"))
        assert res.status_code == 422

    def test_short_password_is_rejected(self, client):
        res = client.post(REGISTER_URL, json=valid_payload(password="short"))
        assert res.status_code == 422

    def test_cannot_self_assign_admin_role(self, client):
        res = client.post(REGISTER_URL, json=valid_payload(role="admin"))
        assert res.status_code == 201
        assert res.json()["role"] == "user"


class TestLogin:
    def _register(self, client):
        client.post(REGISTER_URL, json=valid_payload())

    def test_login_returns_jwt(self, client):
        self._register(client)
        res = client.post(LOGIN_URL, json={"email": "asha@example.com", "password": "secret123"})
        assert res.status_code == 200
        body = res.json()
        assert body["token_type"] == "bearer"
        payload = pyjwt.decode(body["access_token"], SECRET_KEY, algorithms=[ALGORITHM])
        assert payload["role"] == "user"
        assert body["user"]["email"] == "asha@example.com"

    def test_login_is_case_insensitive_on_email(self, client):
        self._register(client)
        res = client.post(LOGIN_URL, json={"email": "ASHA@example.com", "password": "secret123"})
        assert res.status_code == 200

    def test_wrong_password_is_rejected(self, client):
        self._register(client)
        res = client.post(LOGIN_URL, json={"email": "asha@example.com", "password": "wrongpass1"})
        assert res.status_code == 401

    def test_unknown_email_is_rejected_with_same_message(self, client):
        self._register(client)
        bad_pw = client.post(LOGIN_URL, json={"email": "asha@example.com", "password": "wrongpass1"})
        no_user = client.post(LOGIN_URL, json={"email": "nobody@example.com", "password": "secret123"})
        assert no_user.status_code == 401
        assert no_user.json()["detail"] == bad_pw.json()["detail"]


class TestProtectedRoutes:
    def test_missing_token_is_401(self, client):
        assert client.get(ME_URL).status_code == 401

    def test_garbage_token_is_401(self, client):
        res = client.get(ME_URL, headers={"Authorization": "Bearer not.a.token"})
        assert res.status_code == 401

    def test_expired_token_is_401(self, client):
        expired = pyjwt.encode(
            {"sub": "1", "role": "user", "exp": int(time.time()) - 10},
            SECRET_KEY, algorithm=ALGORITHM,
        )
        res = client.get(ME_URL, headers={"Authorization": f"Bearer {expired}"})
        assert res.status_code == 401

    def test_valid_token_returns_current_user(self, client):
        res = client.get(ME_URL, headers=auth_header(client))
        assert res.status_code == 200
        assert res.json()["email"] == "asha@example.com"


class TestAdminGuard:
    def test_normal_user_is_forbidden(self):
        with pytest.raises(HTTPException) as exc:
            require_admin(User(role="user"))
        assert exc.value.status_code == 403

    def test_admin_is_allowed(self):
        admin = User(role="admin")
        assert require_admin(admin) is admin