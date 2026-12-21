from decimal import Decimal


def test_created_portfolio_is_returned(client):
    response = client.post("/portfolios", json={"name": "Growth", "description": "Tech stocks"})
    assert response.status_code == 201
    assert response.get_json() == {"name": "Growth", "description": "Tech stocks"}


def test_portfolios_are_listed_by_name(client):
    client.post("/portfolios", json={"name": "Income", "description": "Dividends"})
    client.post("/portfolios", json={"name": "Growth", "description": "Tech stocks"})

    response = client.get("/portfolios")
    assert response.status_code == 200
    assert response.get_json() == {"portfolios": [
        {"name": "Growth", "description": "Tech stocks"},
        {"name": "Income", "description": "Dividends"},
    ]}


def test_duplicate_portfolio_name_is_refused(client):
    client.post("/portfolios", json={"name": "Growth", "description": "Tech stocks"})

    response = client.post("/portfolios", json={"name": "GROWTH", "description": "Another"})
    assert response.status_code == 409
    assert "already exists" in response.get_json()["error"]
    assert len(client.get("/portfolios").get_json()["portfolios"]) == 1


def test_portfolio_without_description_is_refused(client):
    response = client.post("/portfolios", json={"name": "Growth"})
    assert response.status_code == 400
    assert response.get_json()["details"][0]["field"] == "description"
    assert client.get("/portfolios").get_json() == {"portfolios": []}


# deleting

def test_empty_portfolio_can_be_deleted(client):
    client.post("/portfolios", json={"name": "Growth", "description": "Tech stocks"})

    response = client.delete("/portfolios/Growth")
    assert response.status_code == 200
    assert response.get_json() == {"message": "Portfolio deleted"}
    assert client.get("/portfolios").get_json() == {"portfolios": []}


def test_deleting_unknown_portfolio_is_refused(client):
    client.post("/portfolios", json={"name": "Growth", "description": "Tech stocks"})

    response = client.delete("/portfolios/Income")
    assert response.status_code == 404
    assert "income" in response.get_json()["error"].lower()
    assert len(client.get("/portfolios").get_json()["portfolios"]) == 1


def test_portfolio_holding_shares_cannot_be_deleted(funded_api, set_prices):
    set_prices({"AAPL": Decimal("100")})
    funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL", "quantity": "1"})

    response = funded_api.delete("/portfolios/Growth")
    assert response.status_code == 422
    assert response.get_json()["error"].startswith("Cannot delete")
    assert len(funded_api.get("/portfolios").get_json()["portfolios"]) == 1
    assert funded_api.get("/portfolios/Growth/summary").get_json()["positions"][0]["ticker"] == "AAPL"


def test_portfolio_with_all_shares_sold_can_be_deleted(funded_api, set_prices):
    set_prices({"AAPL": Decimal("100")})
    funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL", "quantity": "1"})
    set_prices({"AAPL": Decimal("120")})
    funded_api.post("/portfolios/Growth/sells", json={"ticker": "AAPL", "quantity": "1"})

    response = funded_api.delete("/portfolios/Growth")
    assert response.status_code == 200
    # 10,000 - 100 + 120 = 10,020, and deleting doesn't change the cash
    assert funded_api.get("/account").get_json() == {"balance": "10020.00"}


# summary

def test_summary_shows_positions_and_totals_as_text(funded_api, set_prices):
    # AAPL: 10 x 130 = 1,300 value, (130 - 100) x 10 = 300 gain
    set_prices({"AAPL": Decimal("100")})
    funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL", "quantity": "10"})
    set_prices({"AAPL": Decimal("130")})

    response = funded_api.get("/portfolios/Growth/summary")
    assert response.status_code == 200
    body = response.get_json()
    assert body["name"] == "Growth"
    assert body["description"] == "Tech stocks"
    position = body["positions"][0]
    assert position["ticker"] == "AAPL"
    assert Decimal(position["quantity"]) == Decimal("10")
    assert Decimal(position["average_cost"]) == Decimal("100")
    assert Decimal(position["current_price"]) == Decimal("130")
    assert Decimal(position["market_value"]) == Decimal("1300")
    assert Decimal(position["unrealized_gain"]) == Decimal("300")
    assert Decimal(body["total_market_value"]) == Decimal("1300")
    assert Decimal(body["total_unrealized_gain"]) == Decimal("300")
    assert Decimal(body["realized_gain"]) == Decimal("0")
    assert body["unpriced_tickers"] == []
    # every amount is text, never a JSON number
    assert isinstance(body["total_market_value"], str)


def test_summary_marks_asset_without_price_as_unavailable(funded_api, set_prices):
    # only AAPL has a price: totals are 10 x 130 = 1,300 and (130 - 100) x 10 = 300
    funded_api.post("/assets", json={"ticker": "MSFT", "issuer": "Microsoft"})
    set_prices({"AAPL": Decimal("100"), "MSFT": Decimal("200")})
    funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL", "quantity": "10"})
    funded_api.post("/portfolios/Growth/buys", json={"ticker": "MSFT", "quantity": "5"})
    set_prices({"AAPL": Decimal("130")})

    response = funded_api.get("/portfolios/Growth/summary")
    assert response.status_code == 200
    body = response.get_json()
    msft = [p for p in body["positions"] if p["ticker"] == "MSFT"][0]
    assert msft["current_price"] is None
    assert msft["market_value"] is None
    assert msft["unrealized_gain"] is None
    assert body["unpriced_tickers"] == ["MSFT"]
    assert Decimal(body["total_market_value"]) == Decimal("1300")
    assert Decimal(body["total_unrealized_gain"]) == Decimal("300")


def test_summary_of_unknown_portfolio_is_refused(client):
    response = client.get("/portfolios/Income/summary")
    assert response.status_code == 404
    assert "income" in response.get_json()["error"].lower()
