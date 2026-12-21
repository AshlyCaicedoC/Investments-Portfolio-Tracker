from decimal import Decimal

from portfolio_tracker.service import price_service


# buying

def test_buy_happens_at_the_current_price(funded_api, set_prices):
    # 10 x 150 = 1,500, so the cash goes from 10,000 to 8,500
    set_prices({"AAPL": Decimal("150")})

    response = funded_api.post("/portfolios/Growth/buys", json={"ticker": "aapl", "quantity": "10"})
    assert response.status_code == 201
    body = response.get_json()
    assert body["portfolio"] == "Growth"
    assert body["ticker"] == "AAPL"
    assert body["side"] == "buy"
    assert Decimal(body["quantity"]) == Decimal("10")
    assert Decimal(body["price"]) == Decimal("150")
    assert Decimal(body["total"]) == Decimal("1500")
    assert body["balance"] == "8500.00"
    assert funded_api.get("/account").get_json() == {"balance": "8500.00"}


def test_buy_costing_more_than_cash_is_refused(funded_api, set_prices):
    # 100 x 100.01 = 10,001, one dollar over
    set_prices({"AAPL": Decimal("100.01")})

    response = funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL", "quantity": "100"})
    assert response.status_code == 422
    assert response.get_json()["error"] == "You do not have enough cash to complete this purchase."
    assert funded_api.get("/account").get_json() == {"balance": "10000.00"}
    assert funded_api.get("/portfolios/Growth/summary").get_json()["positions"] == []


def test_buy_in_unknown_portfolio_is_refused(funded_api):
    response = funded_api.post("/portfolios/Income/buys", json={"ticker": "AAPL", "quantity": "1"})
    assert response.status_code == 404
    assert funded_api.get("/account").get_json() == {"balance": "10000.00"}


def test_buy_of_unknown_ticker_is_refused(funded_api):
    response = funded_api.post("/portfolios/Growth/buys", json={"ticker": "MSFT", "quantity": "1"})
    assert response.status_code == 404
    assert "MSFT" in response.get_json()["error"]
    assert funded_api.get("/account").get_json() == {"balance": "10000.00"}


def test_buy_of_zero_shares_is_refused_without_asking_for_a_price(funded_api, monkeypatch):
    # a trade we would refuse anyway must not use up a request to the supplier
    calls = []

    def counting_get_price(ticker):
        calls.append(ticker)
        return Decimal("100")

    monkeypatch.setattr(price_service, "get_price", counting_get_price)

    response = funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL", "quantity": "0"})
    assert response.status_code == 422
    assert response.get_json()["error"] == "Quantity must be greater than zero."
    assert calls == []
    assert funded_api.get("/account").get_json() == {"balance": "10000.00"}


def test_buy_with_missing_quantity_is_refused(funded_api):
    response = funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL"})
    assert response.status_code == 400
    assert response.get_json()["details"][0]["field"] == "quantity"
    assert funded_api.get("/account").get_json() == {"balance": "10000.00"}


def test_buy_without_a_price_is_refused(funded_api):
    # no set_prices: the price source has no price to give
    response = funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL", "quantity": "1"})
    assert response.status_code == 503
    assert response.get_json()["error"]
    assert funded_api.get("/account").get_json() == {"balance": "10000.00"}
    assert funded_api.get("/portfolios/Growth/summary").get_json()["positions"] == []


# selling

def test_sell_happens_at_the_current_price(funded_api, set_prices):
    # buy 10 at 100, sell 4 at 160: gain (160 - 100) x 4 = 240
    # cash: 10,000 - 1,000 + 640 = 9,640
    set_prices({"AAPL": Decimal("100")})
    funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL", "quantity": "10"})
    set_prices({"AAPL": Decimal("160")})

    response = funded_api.post("/portfolios/Growth/sells", json={"ticker": "AAPL", "quantity": "4"})
    assert response.status_code == 201
    body = response.get_json()
    assert body["side"] == "sell"
    assert body["ticker"] == "AAPL"
    assert Decimal(body["quantity"]) == Decimal("4")
    assert Decimal(body["price"]) == Decimal("160")
    assert Decimal(body["total"]) == Decimal("640")
    assert Decimal(body["realized_gain"]) == Decimal("240")
    assert body["balance"] == "9640.00"


def test_selling_more_shares_than_held_is_refused(funded_api, set_prices):
    set_prices({"AAPL": Decimal("100")})
    funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL", "quantity": "10"})

    response = funded_api.post("/portfolios/Growth/sells", json={"ticker": "AAPL", "quantity": "10.01"})
    assert response.status_code == 422
    assert response.get_json()["error"] == "You cannot sell more shares than you own."
    assert funded_api.get("/account").get_json() == {"balance": "9000.00"}
    position = funded_api.get("/portfolios/Growth/summary").get_json()["positions"][0]
    assert Decimal(position["quantity"]) == Decimal("10")


def test_sell_in_unknown_portfolio_is_refused(funded_api):
    response = funded_api.post("/portfolios/Income/sells", json={"ticker": "AAPL", "quantity": "1"})
    assert response.status_code == 404
    assert funded_api.get("/account").get_json() == {"balance": "10000.00"}


def test_sell_with_quantity_as_json_number_is_refused(funded_api):
    response = funded_api.post("/portfolios/Growth/sells", json={"ticker": "AAPL", "quantity": 1})
    assert response.status_code == 400
    assert response.get_json()["details"][0]["field"] == "quantity"
    assert funded_api.get("/account").get_json() == {"balance": "10000.00"}


def test_sell_without_a_price_is_refused(funded_api, set_prices):
    set_prices({"AAPL": Decimal("100")})
    funded_api.post("/portfolios/Growth/buys", json={"ticker": "AAPL", "quantity": "10"})
    set_prices({})

    response = funded_api.post("/portfolios/Growth/sells", json={"ticker": "AAPL", "quantity": "1"})
    assert response.status_code == 503
    assert funded_api.get("/account").get_json() == {"balance": "9000.00"}
    set_prices({"AAPL": Decimal("100")})
    position = funded_api.get("/portfolios/Growth/summary").get_json()["positions"][0]
    assert Decimal(position["quantity"]) == Decimal("10")
