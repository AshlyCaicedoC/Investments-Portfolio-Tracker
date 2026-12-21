from decimal import Decimal 

import pytest
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from portfolio_tracker import database
from portfolio_tracker.service import portfolio_service, price_service, asset_service, cash_service
import portfolio_tracker.models
from portfolio_tracker.errors.price_errors import PriceUnavailableError
from portfolio_tracker.api import create_app
from portfolio_tracker.market_data import alpha_vantage

@pytest.fixture(autouse=True)
def empty_db(monkeypatch):
    # connect to an in-memory database instead of the real one
    engine = create_engine("sqlite://")
    database.Base.metadata.create_all(engine)
    # transaction() asks SessionLocal for every session, so point it at the test engine
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine, expire_on_commit=False))

    def no_price(ticker):
        raise PriceUnavailableError(f"No price set for {ticker} in this test")
    
    monkeypatch.setattr(price_service, "get_price", no_price)
    
    # empty the price cache before every test so a saved price doesn't carry over to the next one
    monkeypatch.setattr(alpha_vantage, "price_cache", {})
    
    yield
    engine.dispose()

@pytest.fixture
def set_prices(monkeypatch):
    # replaces the price source with prices the test chooses
    def _set(fake_prices):
        def fake_get_price(ticker):
            if ticker not in fake_prices:
                raise PriceUnavailableError(f"No price for {ticker}")
            return fake_prices[ticker]
        monkeypatch.setattr(price_service, "get_price", fake_get_price)
    return _set

@pytest.fixture
def funded_portfolio():
    # 10,000 in cash, a portfolio called Growth, and AAPL added as an asset
    cash_service.deposit_cash(Decimal("10000"))
    portfolio_service.create_portfolio("Growth", "Tech stocks")
    asset_service.add_asset("AAPL", "Apple Inc.")

@pytest.fixture
def client():
    app = create_app()
    return app.test_client()

@pytest.fixture
def funded_api(client):
    client.post("/account/deposits", json={"amount": "10000"})
    client.post("/portfolios", json={"name": "Growth", "description": "Tech stocks"})
    client.post("/assets", json={"ticker": "AAPL", "issuer": "Apple Inc."})
    return client