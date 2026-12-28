# PocketPay-Server/tests/test_user_api.py


def test_user_api(client, auth_headers):
    response = client.get(
        "/user/profile",
        headers=auth_headers
    )
    assert response.status_code == 200