# PocketPay-Server/tests/test_other_api.py


def test_get_countries_returns_successful_response(client):
    response = client.get("/country/counties")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert isinstance(body["data"]["countries"], list)


def test_country_entries_include_expected_fields(client):
    response = client.get("/country/counties")

    assert response.status_code == 200
    countries = response.json()["data"]["countries"]
    expected_fields = {
        "country_id",
        "country_name",
        "country_code",
        "flag_emoji",
        "currency",
        "currency_symbol",
    }

    for country in countries:
        assert expected_fields <= country.keys()


def test_bank_list_requires_authentication(client):
    response = client.get("/bank/banks")

    assert response.status_code == 401
