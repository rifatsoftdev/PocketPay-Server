import os
import tempfile

import pytest
import redis
from fastapi.testclient import TestClient

# database.py creates its schema when imported, so point the test process at an
# isolated SQLite file before importing the application.
_test_db_fd, TEST_DB_PATH = tempfile.mkstemp(prefix="pocketpay_pytest_", suffix=".db")
os.close(_test_db_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

from app.constants import ENV
from app.core.database import SessionLocal, engine
from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_database():
    yield
    engine.dispose()
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def redis_test_client():
    """Synchronous Redis client for reading values written by the app."""
    test_redis = redis.Redis.from_url(ENV.REDIS_URL, decode_responses=True)
    try:
        yield test_redis
    finally:
        test_redis.close()
