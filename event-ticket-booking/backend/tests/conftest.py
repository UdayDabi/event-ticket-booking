"""Shared fixtures. Tests use a throwaway SQLite *file* DB per test (isolated)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401
from app.database import Base, get_db
from app.main import app
from app.models import User
from app.security import hash_password


@pytest.fixture()
def session_factory(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False)
    engine.dispose()


@pytest.fixture()
def client(session_factory):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_headers(client, session_factory):
    """Create an admin directly in the DB, log in, return the auth header."""
    with session_factory() as db:
        db.add(User(name="Admin", email="admin@example.com",
                    password_hash=hash_password("AdminPass123"), role="admin"))
        db.commit()
    token = client.post("/api/auth/login", json={
        "email": "admin@example.com", "password": "AdminPass123"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def user_headers(client):
    """Register a normal user, log in, return the auth header."""
    client.post("/api/auth/register", json={
        "name": "Asha", "email": "asha@example.com", "password": "secret123"})
    token = client.post("/api/auth/login", json={
        "email": "asha@example.com", "password": "secret123"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}