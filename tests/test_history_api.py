# PocketPay-Server/tests/test_history_api.py


def test_transactions_history(client, auth_headers):
    response = client.get(
        "/history/all-transactions",
        headers=auth_headers
    )
    assert response.status_code == 200


def test_notifications_history(client, auth_headers):
    response = client.get(
        "/history/all-notifications",
        headers=auth_headers
    )
    assert response.status_code == 200