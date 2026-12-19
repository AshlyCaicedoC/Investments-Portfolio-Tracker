import logging
from decimal import Decimal
from portfolio_tracker.service.asset_service import find_asset
from portfolio_tracker.errors.asset_errors import InvalidPriceError

logger = logging.getLogger(__name__)



def get_price(ticker):
    ticker = ticker.strip().upper()
    return prices.get(ticker)