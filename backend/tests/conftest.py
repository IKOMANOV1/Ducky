import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app, init_data
from app.models import Role, User
from app.security import hash_password


@pytest.fixture()
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    session = Session()
    init_data(session)
    yield session
    session.close()


@pytest.fixture()
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)  # bez "with": lifespan (PostgreSQL) nie jest uruchamiany
    app.dependency_overrides.clear()


@pytest.fixture()
def make_user(db):
    def _make(email: str, role: str, password: str = "haslo12345") -> User:
        r = db.scalar(select(Role).where(Role.name == role))
        u = User(email=email, password_hash=hash_password(password), role=r)
        db.add(u)
        db.commit()
        return u

    return _make


def token_for(client, email: str, password: str = "haslo12345") -> dict:
    resp = client.post("/api/auth/login", data={"username": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}
