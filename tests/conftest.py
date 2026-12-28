# PocketPay-Server/tests/conftest.py

import os
import tempfile
import pytest
import redis

from fastapi.testclient import TestClient

from app.constants import ENV
from app.core.db.database import SessionLocal, engine
from app.main import app



# database.py creates its schema when imported, so point the test process at an
# isolated SQLite file before importing the application.
_test_db_fd, TEST_DB_PATH = tempfile.mkstemp(prefix="pocketpay_pytest_", suffix=".db")
os.close(_test_db_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"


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


@pytest.fixture
def test_user():
    return {
        "email": "test@example.com",
        "password": "StrongPassword123"
    }

@pytest.fixture
def device_headers():
    return {
        "X-Device-UUID": "8f3a2c91-1234-4567-8901-123456789abc",
        "X-Device-Name": "Samsung Galaxy A52",
        "X-Device-Type": "android",
        "X-Platform": "Android 14"
    }


@pytest.fixture
def auth_tokens(client, redis_test_client, test_user, device_headers):

    # Step 1: Login
    response = client.post(
        "/auth/login",
        json={
            "email_address": test_user["email"],
            "user_password": test_user["password"]
        },
        headers=device_headers
    )

    assert response.status_code == 200

    login_data = response.json()["data"]
    assert login_data["requires_2fa"] is True

    # Step 2: Get OTP from Redis
    email = login_data["email_address"]
    otp_token = login_data["otp_token"]
    otp = redis_test_client.get(f"login_otp:{email}")

    assert otp is not None

    # Step 3: Verify Login OTP
    response = client.post(
        "/auth/login-verification",
        json={
            "otp_token": otp_token,
            "email_address": email,
            "otp": otp
        },
        headers=device_headers
    )

    assert response.status_code == 200

    data = response.json()["data"]

    # Step 4: Return tokens
    return {
        "access_token": data["access_token"],
        "refresh_token": data["refresh_token"]
    }


@pytest.fixture
def auth_headers(auth_tokens, device_headers):
    return {
        **device_headers,
        "Authorization": f"Bearer {auth_tokens['access_token']}"
    }