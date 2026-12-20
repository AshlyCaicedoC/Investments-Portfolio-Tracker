import logging
from decimal import Decimal
from portfolio_tracker.service.asset_service import find_asset
from portfolio_tracker.errors.asset_errors import InvalidPriceError
from portfolio_tracker.market_data import  alpha_vantage


logger = logging.getLogger(__name__)


def get_price(ticker):
    ticker = ticker.strip().upper()
    return alpha_vantage.fetch_prices(ticker)