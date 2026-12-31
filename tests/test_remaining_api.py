# PocketPay-Server/tests/test_remaining_api.py

import pytest


# Protected API routes should reject requests that do not have a valid user or
# admin session. Keep the route list here broad so an unprotected endpoint or a
# broken auth boundary is caught by the test suite.
PROTECTED_API_ROUTES = [
    ("post", "/agent/profile"),
    ("get", "/agent/profile"),
    ("patch", "/agent/profile"),
    ("post", "/merchant/profile"),
    ("get", "/merchant/profile"),
    ("patch", "/merchant/profile"),
    ("post", "/bill-provider/profile"),
    ("get", "/bill-provider/profile"),
    ("patch", "/bill-provider/profile"),
    ("get", "/bank/banks"),
    ("post", "/bank/pocket2bank"),
    ("post", "/bank/bank2pocket"),
    ("get", "/bill/providers"),
    ("get", "/bill/providers/electricity"),
    ("post", "/bill/pay-bill"),
    ("post", "/bill/new-provider"),
    ("post", "/country/add-new-country"),
    ("put", "/country/country-edit/1"),
    ("post", "/country/inactive-country"),
    ("post", "/country/active-country"),
    ("post", "/dev/make-payment"),
    ("post", "/dev/request-developer"),
    ("post", "/dev/cancel-developer"),
    ("post", "/donation/donate"),
    ("post", "/donation/new-organization"),
    ("post", "/donation/remove-organization"),
    ("put", "/donation/organization-edit/1"),
    ("post", "/offer/add-offer"),
    ("put", "/offer/edit-offer"),
    ("delete", "/offer/delete-offer/1"),
    ("post", "/qr/generate-qr"),
    ("post", "/recharge/recharge"),
    ("post", "/recharge/new-operator"),
    ("post", "/recharge/deactivate-operator"),
    ("post", "/recharge/activate-operator"),
    ("post", "/tfa/totp-tfa-setup"),
    ("post", "/tfa/totp-tfa-confirm"),
    ("post", "/tfa/totp-tfa-disable"),
    ("post", "/tfa/email-tfa-confirm"),
    ("post", "/tfa/email-tfa-disable"),
    ("post", "/tfa/sms-tfa-setup"),
    ("post", "/tfa/sms-tfa-confirm"),
    ("post", "/tfa/sms-tfa-disable"),
    ("post", "/auth/logout"),
    ("post", "/auth/logout-all"),
    ("post", "/auth/send-otp"),
    ("post", "/auth/verify-otp"),
    ("post", "/auth/send-fcm-token"),
    ("post", "/auth/reset-password"),
    ("get", "/auth/reset-password/test-token"),
    ("post", "/auth/delete-account"),
    ("post", "/auth/change-password"),
    ("post", "/auth/link-google"),
    ("get", "/history/all-transactions"),
    ("get", "/history/all-notifications"),
    ("get", "/history/all-session"),
    ("get", "/user/profile"),
    ("post", "/user/profile/update"),
    ("post", "/user/image-upload"),
    ("post", "/user/kyc/submit"),
    ("get", "/wallet/balance"),
    ("post", "/wallet/sent-money"),
    ("get", "/wallet/transaction-details/transaction-1"),
    ("get", "/admin/dashboard/stats"),
    ("get", "/admin/users-list"),
    ("get", "/admin/transactions-list"),
    ("get", "/admin/transactions/1"),
    ("post", "/admin/transactions/1/cancel"),
    ("get", "/admin/wallets-list"),
    ("get", "/admin/list-kyc-request"),
    ("get", "/admin/kyc-request-details/1"),
    ("post", "/admin/update-kyc-request"),
    ("post", "/admin/users/1/notify"),
    ("get", "/admin/delete-account-requests-list"),
    ("post", "/admin/delete-account-requests/1/approve"),
    ("post", "/admin/delete-account-requests/1/reject"),
    ("post", "/admin/logout"),
    ("get", "/admin/profile-data"),
    ("put", "/admin/profile"),
    ("post", "/admin/create"),
    ("get", "/admin/list"),
    ("put", "/admin/1"),
    ("post", "/admin/1/reset-password"),
    ("delete", "/admin/1"),
    ("post", "/admin/change-password"),
    ("get", "/admin/users/1"),
    ("get", "/admin/settings/fetch"),
    ("post", "/admin/settings/update/general"),
    ("get", "/admin/transaction-fees/list"),
    ("put", "/admin/transaction-fees/fee-1"),
]

PROTECTED_API_BODIES = {
    "/donation/new-organization": {
        "organization_name": "Test charity",
        "description": "Test donation organization",
    },
    "/donation/remove-organization": {"organization_id": 1},
    "/donation/organization-edit/1": {
        "organization_name": "Test charity",
        "description": "Updated test organization",
    },
    "/offer/add-offer": {
        "image_url": "https://example.com/offer.png",
        "title": "Test offer",
        "description": "Test offer description",
        "expires_at": "2099-01-01T00:00:00Z",
    },
    "/offer/edit-offer": {
        "offer_id": 1,
        "title": "Updated offer",
    },
    "/recharge/new-operator": {
        "user_id": "admin-1",
        "access_token": "invalid",
        "android_id": "test-device",
        "android_uuid": "test-device-uuid",
        "user_password": "test-password",
        "operator_name": "Test operator",
        "country_code": "+88",
        "logo_url": "https://example.com/operator.png",
        "configuration": {
            "provider_name": "Test provider",
            "api_base_url": "https://example.com",
            "api_endpoint": "/api",
            "authentication_type": "none",
        },
    },
    "/recharge/deactivate-operator": {
        "user_id": "admin-1",
        "access_token": "invalid",
        "device_id": "test-device",
        "device_uuid": "test-device-uuid",
        "user_password": "test-password",
        "operator_id": "operator-1",
    },
    "/recharge/activate-operator": {
        "user_id": "admin-1",
        "access_token": "invalid",
        "device_id": "test-device",
        "device_uuid": "test-device-uuid",
        "user_password": "test-password",
        "operator_id": "operator-1",
    },
}


@pytest.mark.parametrize("method, path", PROTECTED_API_ROUTES)
def test_protected_api_routes_require_authentication(client, method, path):
    request_kwargs = {}
    if path in PROTECTED_API_BODIES:
        request_kwargs["json"] = PROTECTED_API_BODIES[path]
    response = getattr(client, method)(path, **request_kwargs)

    assert response.status_code == 401, (method.upper(), path, response.text)


@pytest.mark.parametrize(
    "path",
    [
        "/donation/organization",
        "/offer/offers",
        "/recharge/operators",
    ],
)
def test_public_catalog_apis_are_accessible(client, path):
    response = client.get(path)

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_public_offer_detail_reports_missing_offer(client):
    response = client.get("/offer/offers/999999")

    assert response.status_code == 404


def test_public_set_password_requires_a_valid_reset_token(client):
    response = client.post(
        "/auth/set-password",
        json={"password_token": "invalid-token", "new_password": "StrongPassword123"},
    )

    assert response.status_code == 400


@pytest.mark.parametrize(
    "path",
    ["/auth/google-login", "/admin/login", "/admin/refresh-access-token"],
)
def test_public_auth_apis_require_request_data(client, path):
    response = client.post(path, json={})

    assert response.status_code == 422
