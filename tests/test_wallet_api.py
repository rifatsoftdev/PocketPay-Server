# PocketPay-Server/tests/test_wallet_api.py


def test_wallet_api(client, auth_headers):
    response = client.get(
        "/wallet/balance",
        headers=auth_headers
    )
    assert response.status_code == 200