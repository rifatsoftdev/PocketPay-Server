# PocketPay-Server/tests/test_partner_profile_api.py

import uuid
import pytest

from app.enums import ActivityStatus
from app.models import (
    AccountTable,
    AgentProfileTable,
    BillProviderProfileTable,
    CountryTable,
    MerchantProfileTable,
    SessionTable,
    SettingsTable,
)
from app.services.auth.token_service import TokenService


def _ensure_country_code(db) -> str:
    country = db.query(CountryTable).first()
    if country:
        return country.country_code
    country = CountryTable(
        country_id=f"ctry_{uuid.uuid4().hex[:8]}",
        country_name="Testland",
        country_code="+88",
        country_iso="TST",
        flag_emoji="🏳️",
        currency="BDT",
        currency_symbol="৳",
        status=ActivityStatus.ACTIVE,
    )
    db.add(country)
    db.commit()
    return country.country_code


def _create_user_headers(db):
    country_code = _ensure_country_code(db)
    suffix = uuid.uuid4().hex[:8]
    account_id = f"acc_{suffix}"
    session_id = f"sess_{suffix}"
    account = AccountTable(
        account_id=account_id,
        email_address=f"partner_{suffix}@example.com",
        country_code=country_code,
        phone_number=f"17{int(suffix, 16) % 100000000:08d}",
        account_number=f"99{int(suffix, 16) % 100000000:08d}",
        password_hash=None,
    )
    settings = SettingsTable(account_id=account_id, account_locked=False)
    device_headers = {
        "X-Device-UUID": f"device-{suffix}",
        "X-Device-Name": "Test Device",
        "X-Device-Type": "android",
        "X-Platform": "Android 14",
    }
    session = SessionTable(
        session_id=session_id,
        account_id=account_id,
        device_uuid=device_headers["X-Device-UUID"],
        device_name=device_headers["X-Device-Name"],
        device_type=device_headers["X-Device-Type"],
        platform=device_headers["X-Platform"],
        otp_verified=True,
        is_login=True,
    )
    db.add_all([account, settings, session])
    db.commit()

    token = TokenService().create_access_token(
        account_id=account_id,
        token_id=f"tok_{suffix}",
        session_id=session_id,
    )
    return {
        **device_headers,
        "Authorization": f"Bearer {token}",
    }, account_id


def _delete_user(db, account_id: str):
    db.query(AgentProfileTable).filter_by(account_id=account_id).delete()
    db.query(MerchantProfileTable).filter_by(account_id=account_id).delete()
    db.query(BillProviderProfileTable).filter_by(account_id=account_id).delete()
    db.query(SessionTable).filter_by(account_id=account_id).delete()
    db.query(SettingsTable).filter_by(account_id=account_id).delete()
    db.query(AccountTable).filter_by(account_id=account_id).delete()
    db.commit()


@pytest.fixture
def partner_auth_headers(db):
    headers, account_id = _create_user_headers(db)
    try:
        yield headers, account_id
    finally:
        _delete_user(db, account_id)


def test_agent_profile_crud_and_conflicts(client, partner_auth_headers):
    headers, _ = partner_auth_headers

    missing = client.get("/agent/profile", headers=headers)
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Agent profile not found"

    # extra="forbid" must reject account_id in body
    forbidden = client.post(
        "/agent/profile",
        json={
            "account_id": "should-fail",
            "agent_name": "Example Agent",
            "shop_name": "Example Shop",
        },
        headers=headers,
    )
    assert forbidden.status_code == 422

    created = client.post(
        "/agent/profile",
        json={
            "agent_name": "Example Agent",
            "shop_name": "Example Shop",
            "agent_logo_url": None,
            "agent_address": "Example address",
        },
        headers=headers,
    )
    assert created.status_code == 201
    body = created.json()
    assert body["success"] is True
    profile = body["data"]["profile"]
    assert profile["agent_name"] == "Example Agent"
    assert profile["shop_name"] == "Example Shop"
    assert profile["agent_logo_url"] is None
    assert profile["agent_address"] == "Example address"
    assert "status" not in profile

    duplicate = client.post(
        "/agent/profile",
        json={
            "agent_name": "Another Agent",
            "shop_name": "Another Shop",
        },
        headers=headers,
    )
    assert duplicate.status_code == 409

    fetched = client.get("/agent/profile", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["data"]["profile"]["shop_name"] == "Example Shop"

    updated = client.patch(
        "/agent/profile",
        json={"shop_name": "Updated Shop"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["profile"]["shop_name"] == "Updated Shop"
    assert updated.json()["data"]["profile"]["agent_name"] == "Example Agent"


def test_merchant_profile_crud_and_conflicts(client, partner_auth_headers):
    headers, _ = partner_auth_headers

    missing = client.get("/merchant/profile", headers=headers)
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Merchant profile not found"

    created = client.post(
        "/merchant/profile",
        json={
            "merchant_name": "Example Merchant",
            "merchant_logo_url": "https://example.com/logo.png",
            "merchant_address": "Example address",
        },
        headers=headers,
    )
    assert created.status_code == 201
    body = created.json()
    assert body["success"] is True
    profile = body["data"]["profile"]
    assert profile["merchant_name"] == "Example Merchant"
    assert profile["merchant_logo_url"] == "https://example.com/logo.png"
    assert "status" not in profile

    duplicate = client.post(
        "/merchant/profile",
        json={"merchant_name": "Second Merchant"},
        headers=headers,
    )
    assert duplicate.status_code == 409

    fetched = client.get("/merchant/profile", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["data"]["profile"]["merchant_name"] == "Example Merchant"

    updated = client.patch(
        "/merchant/profile",
        json={"merchant_address": "New address"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["profile"]["merchant_address"] == "New address"


def test_bill_provider_profile_crud_and_company_name_conflict(
    client, db, partner_auth_headers
):
    headers, _ = partner_auth_headers

    missing = client.get("/bill-provider/profile", headers=headers)
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Bill provider profile not found"

    invalid_category = client.post(
        "/bill-provider/profile",
        json={
            "company_name": "Bad Cat Corp",
            "description": "Invalid category test",
            "category": "not_a_real_category",
        },
        headers=headers,
    )
    assert invalid_category.status_code == 422

    created = client.post(
        "/bill-provider/profile",
        json={
            "company_name": "Example Provider",
            "description": "Provider description",
            "category": "electricity",
            "company_logo": None,
            "meta_data": {"support_email": "help@example.com"},
        },
        headers=headers,
    )
    assert created.status_code == 201
    body = created.json()
    assert body["success"] is True
    profile = body["data"]["profile"]
    assert profile["company_name"] == "Example Provider"
    assert profile["category"] == "electricity"
    assert profile["status"] == ActivityStatus.PENDING.value
    assert profile["meta_data"] == {"support_email": "help@example.com"}

    duplicate_user = client.post(
        "/bill-provider/profile",
        json={
            "company_name": "Different Provider",
            "description": "Second profile attempt",
            "category": "water",
        },
        headers=headers,
    )
    assert duplicate_user.status_code == 409

    # Different user trying same company name (case-insensitive) must also get 409
    second_headers, second_account_id = _create_user_headers(db)
    try:
        duplicate_name = client.post(
            "/bill-provider/profile",
            json={
                "company_name": "example provider",
                "description": "Duplicate company name",
                "category": "electricity",
            },
            headers=second_headers,
        )
        assert duplicate_name.status_code == 409
    finally:
        _delete_user(db, second_account_id)

    fetched = client.get("/bill-provider/profile", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["data"]["profile"]["status"] == "pending"

    updated = client.patch(
        "/bill-provider/profile",
        json={"description": "Updated description", "category": "gas"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["profile"]["description"] == "Updated description"
    assert updated.json()["data"]["profile"]["category"] == "gas"
