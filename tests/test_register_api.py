from app.models import AccountTable


def test_register_api(client, redis_test_client, db):
    payload = {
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

    response = client.post(
        "/auth/register",
        json=payload
    )

    assert response.status_code == 200


    # 2. Verify account does not exist yet
    account = db.query(AccountTable).filter_by(
        email_address="test@example.com"
    ).first()

    assert account is None

    # 3. Get test OTPs from Redis
    response_data = response.json()["data"]
    registration_id = response_data["registration_id"]

    email_otp = redis_test_client.get(f"registration:{registration_id}:email")
    phone_otp = redis_test_client.get(f"registration:{registration_id}:phone")

    assert email_otp is not None
    assert phone_otp is not None

    # 4. Verify email and phone with the OTPs
    veryfication_response = client.post(
        "/auth/verify-email-phone",
        json={
            "registration_id": registration_id,
            "phone_otp": phone_otp,
            "email_otp": email_otp
        }
    )

    assert veryfication_response.status_code == 200
    account = db.query(AccountTable).filter_by(
        email_address="test@example.com"
    ).first()
    assert account is not None

    

def test_login_api(client, redis_test_client):
    payload = {
        "email_address": "test@example.com",
        "user_password": "StrongPassword123",
        "device_uuid": "8f3a2c91-1234-4567-8901-123456789abc",
        "device_name": "Samsung Galaxy A52",
        "device_type": "android",
        "platform": "Android 14",
    }

    response = client.post(
        "/auth/login",
        json=payload
    )
   
    assert response.status_code == 200

    response_data = response.json()["data"]
    assert response_data["requires_2fa"] is True
    assert response_data["method"] == "email"
    assert response_data["purpose"] == "login"
    assert response_data["otp_token"]
    assert "access_token" not in response_data


    otp_token = response_data["otp_token"]
    email_address = response_data["email_address"]
    phone_otp = redis_test_client.get(f"login_otp:{email_address}")

    payload = {
        "otp_token": otp_token,
        "email_address": email_address,
        "otp": phone_otp
    }
    response = client.post(
        "auth/login_verification",
        json=payload
    )

    assert response.status_code == 200
    
    
    payload = {
        "email_address": "test@example.com",
        "user_password": "wrong-password",
        "device_uuid": "8f3a2c91-1234-4567-8901-123456789abc",
        "device_name": "Samsung Galaxy A52",
        "device_type": "android",
        "platform": "Android 14",
    }

    response = client.post(
        "/auth/login",
        json=payload
    )

    assert response.status_code == 401

