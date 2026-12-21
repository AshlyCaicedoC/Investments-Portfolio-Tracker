# every refusal, even ones that don't come from a business rule, is JSON with the same shape


def test_unknown_url_gets_a_json_404(client):
    response = client.get("/nothing-here")
    assert response.status_code == 404
    assert response.is_json
    assert set(response.get_json()) == {"error", "details"}


def test_wrong_method_gets_a_json_405(client):
    response = client.put("/account")
    assert response.status_code == 405
    assert response.is_json
    assert set(response.get_json()) == {"error", "details"}


def test_body_that_is_not_json_is_refused(client):
    response = client.post("/account/deposits", data="amount=100",
                           content_type="application/json")
    assert response.status_code == 400
    assert response.get_json()["details"][0]["field"] == "body"
    assert client.get("/account").get_json() == {"balance": "0.00"}


def test_unexpected_error_gets_a_calm_500_without_internals(client, monkeypatch):
    def broken():
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr("portfolio_tracker.api.routes.account.get_cash_balance", broken)

    response = client.get("/account")
    assert response.status_code == 500
    body = response.get_json()
    assert body["error"] == "Something went wrong on our side. Please try again later."
    assert "secret internal detail" not in response.get_data(as_text=True)
