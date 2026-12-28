# PocketPay-Server/tests/test_auth_api.py


def test_register_api(client, redis_test_client, device_headers):
    # Check New Register
    payload = {
        "full_name": "Test User",
        "email_address": "test@example.com",
        "phone_number": "01712345678",
        "country_code": "+88",
        "user_password": "StrongPassword123",
        "referral_account": None
    }
    response = client.post(
        "/auth/register",
        json=payload,
        headers=device_headers
    )
    assert response.status_code == 200

    
    # Verify email and phone with the OTPs
    response_data = response.json()["data"]
    registration_id = response_data["registration_id"]
    email_otp = redis_test_client.get(f"registration:{registration_id}:email")
    phone_otp = redis_test_client.get(f"registration:{registration_id}:phone")

    assert email_otp is not None
    assert phone_otp is not None

    veryfication_response = client.post(
        "/auth/register-verification",
        json={
            "registration_id": registration_id,
            "phone_otp": phone_otp,
            "email_otp": email_otp
        },
        headers=device_headers
    )

    assert veryfication_response.status_code == 201
    

def test_login_api(client, redis_test_client, device_headers):
    # Check Login using currect email password
    payload = {
        "email_address": "test@example.com",
        "user_password": "StrongPassword123"
    }
    response = client.post(
        "/auth/login",
        json=payload,
        headers=device_headers
    )
    assert response.status_code == 200

    response_data = response.json()["data"]
    assert response_data["requires_2fa"] is True
    assert response_data["method"] == "email"
    assert response_data["purpose"] == "login"
    assert response_data["otp_token"]
    assert "access_token" not in response_data

    # Check Login OTP verify
    otp_token = response_data["otp_token"]
    email_address = response_data["email_address"]
    phone_otp = redis_test_client.get(f"login_otp:{email_address}")

    payload = {
        "otp_token": otp_token,
        "email_address": email_address,
        "otp": phone_otp
    }
    response = client.post(
        "auth/login-verification",
        json=payload,
        headers=device_headers
    )
    assert response.status_code == 200


    # Check Login on currect phone password
    payload = {
        "phone_number": "01712345678",
        "country_code": "+88",
        "user_password": "StrongPassword123"
    }
    response = client.post(
        "/auth/login",
        json=payload,
        headers=device_headers
    )
    assert response.status_code == 200

    response_data = response.json()["data"]
    assert response_data["requires_2fa"] is True
    assert response_data["method"] == "email"
    assert response_data["purpose"] == "login"
    assert response_data["otp_token"]
    assert "access_token" not in response_data

    # Check Login OTP verify
    otp_token = response_data["otp_token"]
    email_address = response_data["email_address"]
    phone_otp = redis_test_client.get(f"login_otp:{email_address}")

    payload = {
        "otp_token": otp_token,
        "email_address": email_address,
        "otp": phone_otp
    }
    response = client.post(
        "auth/login-verification",
        json=payload,
        headers=device_headers
    )
    assert response.status_code == 200

    
    # Check Login with wrong password
    payload = {
        "email_address": "test@example.com",
        "user_password": "wrong-password"
    }
    response = client.post(
        "/auth/login",
        json=payload,
        headers=device_headers
    )
    assert response.status_code == 401


    # Check Login with wrong user
    payload = {
        "email_address": "test1@example.com",
        "user_password": "wrong-password"
    }
    response = client.post(
        "/auth/login",
        json=payload,
        headers=device_headers
    )
    assert response.status_code == 404


def test_refresh_access_token(client, auth_tokens, device_headers):
    response = client.post(
        "/auth/refresh-access-token",
        json={"refresh_token": auth_tokens['refresh_token']},
        headers=device_headers
    )
    assert response.status_code == 200
