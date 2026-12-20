import os

# Must be set before the app is imported: tests use a private in-memory database
# and never call a real model or provider.
os.environ.update(
    DATABASE_URL="sqlite://", LLM_ENABLED="false", SCHEDULER_ENABLED="false", DEMO_MODE="true",
    ALLOW_DEMO_SIMULATION="true", JWT_SECRET="test-secret-that-is-at-least-32-bytes-long",
    AUTH_RATE_LIMIT_PER_MINUTE="50", SEARCH_RATE_LIMIT_PER_MINUTE="100", REDIS_URL="",
    SERPAPI_API_KEY="", SERPER_API_KEY="", MARKETPLACE_FEED_URL="",
)

import pytest
from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.main import create_app
from app.utils.security import limiter

LAPTOP_QUERY = (
    "I need a laptop under ₹75,000 for AI/ML development, programming, and gaming. I want at least 16GB RAM, "
    "a dedicated GPU, good battery life, and upgradeable RAM."
)


@pytest.fixture(autouse=True)
def database():
    Base.metadata.create_all(engine)
    limiter.reset()
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def client():
    with TestClient(create_app(background=False)) as c:
        yield c


def register(client, email="user@example.com", password="password123") -> dict:
    response = client.post("/api/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def auth(client):
    return register(client)


def run_search(client, auth, query=LAPTOP_QUERY, **extra) -> dict:
    created = client.post("/api/shopping/search", json={"query": query, **extra}, headers=auth)
    assert created.status_code == 202, created.text
    return client.get(f"/api/shopping/search/{created.json()['search_id']}", headers=auth).json()
