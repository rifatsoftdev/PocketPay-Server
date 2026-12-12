
import pytest
from pydantic import ValidationError

from app.schema import RegisterRequest


@pytest.fixture
def valid_register_data():
    return {
        "full_name": "Test User",
        "email_address": "test@example.com",
        "phone_number": "01712345678",
        "country_code": "+88",
        "user_password": "StrongPassword123",
        "referral_account": None,
        "device_uuid": "8f3a2c91-1234-4567-8901-123456789abc",
        "device_name": "Samsung Galaxy A52",
        "device_type": "android",
        "platform": "Android 14"
    }


def test_register_schema_valid(valid_register_data):
    request = RegisterRequest(**valid_register_data)

    assert request.full_name == "Test User"
    assert request.email_address == "test@example.com"
    assert request.device_type == "android"


def test_register_schema_without_referral(valid_register_data):
    valid_register_data.pop("referral_account")

    request = RegisterRequest(**valid_register_data)

    assert request.referral_account is None


def test_register_schema_invalid_email(valid_register_data):
    valid_register_data["email_address"] = "invalid-email"

    with pytest.raises(ValidationError):
        RegisterRequest(**valid_register_data)


@pytest.mark.parametrize(
    "field",
    [
        "full_name",
        "email_address",
        "phone_number",
        "country_code",
        "user_password",
        "device_uuid",
        "device_name",
        "device_type",
        "platform"
    ]
)
def test_register_schema_missing_required_field(
    valid_register_data, field
):
    valid_register_data.pop(field)

    with pytest.raises(ValidationError):
        RegisterRequest(**valid_register_data)


def test_register_schema_invalid_data_type(valid_register_data):
    valid_register_data["full_name"] = 123

    with pytest.raises(ValidationError):
        RegisterRequest(**valid_register_data)
