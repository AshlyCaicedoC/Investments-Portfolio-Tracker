# API tests: requests go to the app built by the factory, through Flask's test client


def test_balance_starts_at_zero(client):
    response = client.get("/account")
    assert response.status_code == 200
    assert response.get_json() == {"balance": "0.00"}


def test_deposit_adds_to_balance(client):
    response = client.post("/account/deposits", json={"amount": "250.50"})
    assert response.status_code == 201
    assert response.get_json() == {"amount": "250.50", "balance": "250.50"}
    assert client.get("/account").get_json() == {"balance": "250.50"}


def test_deposit_of_zero_is_refused(client):
    client.post("/account/deposits", json={"amount": "100"})

    response = client.post("/account/deposits", json={"amount": "0"})
    assert response.status_code == 422
    assert response.get_json()["error"] == "Deposit amount must be greater than zero."
    assert client.get("/account").get_json() == {"balance": "100.00"}


def test_negative_deposit_is_refused(client):
    client.post("/account/deposits", json={"amount": "100"})

    response = client.post("/account/deposits", json={"amount": "-50"})
    assert response.status_code == 422
    assert client.get("/account").get_json() == {"balance": "100.00"}


def test_deposit_without_amount_is_refused(client):
    response = client.post("/account/deposits", json={})
    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "The request body is not valid."
    assert [problem["field"] for problem in body["details"]] == ["amount"]
    assert client.get("/account").get_json() == {"balance": "0.00"}


def test_deposit_amount_sent_as_a_json_number_is_refused(client):
    # money travels as text, so 100 (a number) is refused and "100" (text) is accepted
    response = client.post("/account/deposits", json={"amount": 100})
    assert response.status_code == 400
    assert response.get_json()["details"][0]["field"] == "amount"
    assert client.get("/account").get_json() == {"balance": "0.00"}


def test_deposit_amount_that_is_not_a_number_is_refused(client):
    response = client.post("/account/deposits", json={"amount": "lots"})
    assert response.status_code == 400
    assert response.get_json()["details"][0]["field"] == "amount"
    assert client.get("/account").get_json() == {"balance": "0.00"}
