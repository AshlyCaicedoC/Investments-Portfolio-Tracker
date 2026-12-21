def test_added_asset_is_returned_in_uppercase(client):
    response = client.post("/assets", json={"ticker": "aapl", "issuer": "Apple Inc."})
    assert response.status_code == 201
    assert response.get_json() == {"ticker": "AAPL", "issuer": "Apple Inc."}


def test_assets_are_listed_by_ticker(client):
    client.post("/assets", json={"ticker": "MSFT", "issuer": "Microsoft"})
    client.post("/assets", json={"ticker": "AAPL", "issuer": "Apple Inc."})

    response = client.get("/assets")
    assert response.status_code == 200
    assert response.get_json() == {"assets": [
        {"ticker": "AAPL", "issuer": "Apple Inc."},
        {"ticker": "MSFT", "issuer": "Microsoft"},
    ]}


def test_no_assets_gives_an_empty_list(client):
    response = client.get("/assets")
    assert response.status_code == 200
    assert response.get_json() == {"assets": []}


def test_duplicate_ticker_is_refused(client):
    client.post("/assets", json={"ticker": "AAPL", "issuer": "Apple Inc."})

    response = client.post("/assets", json={"ticker": "aapl", "issuer": "Another name"})
    assert response.status_code == 409
    assert response.get_json()["error"] == "Asset 'AAPL' already exists"
    assert client.get("/assets").get_json() == {"assets": [
        {"ticker": "AAPL", "issuer": "Apple Inc."},
    ]}


def test_asset_with_missing_fields_lists_every_problem(client):
    response = client.post("/assets", json={})
    assert response.status_code == 400
    fields = [problem["field"] for problem in response.get_json()["details"]]
    assert sorted(fields) == ["issuer", "ticker"]
    assert client.get("/assets").get_json() == {"assets": []}


def test_asset_with_blank_ticker_is_refused(client):
    response = client.post("/assets", json={"ticker": "   ", "issuer": "Apple Inc."})
    assert response.status_code == 400
    assert client.get("/assets").get_json() == {"assets": []}


def test_ticker_longer_than_ten_characters_is_refused(client):
    response = client.post("/assets", json={"ticker": "ABCDEFGHIJK", "issuer": "Too long"})
    assert response.status_code == 400
    assert client.get("/assets").get_json() == {"assets": []}
