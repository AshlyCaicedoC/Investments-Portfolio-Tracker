import requests
import os 
import logging
import time
from dotenv import load_dotenv
from decimal import Decimal,InvalidOperation

from portfolio_tracker.errors.price_errors import PriceUnavailableError


logger = logging.getLogger(__name__)

 
load_dotenv() # to get the secrets from .env file 

BASE_URL= "https://www.alphavantage.co"
TIMEOUT= 10 
CACHE_SECONDS = 300
price_cache = {}

def fetch_prices(ticker):
    saved = price_cache.get(ticker)
    if saved is not None:
        price, fetched_at = saved
        if time.monotonic() - fetched_at < CACHE_SECONDS:
            logger.info("Using saved price for %s: %s", ticker, price)
            return price
        
    api_key= os.getenv("ALPHA_VANTAGE_API_KEY")
    if not api_key:
        logger.error(" No Alpha Vantage API key configured; cannot fetch price for %s", ticker)
        raise PriceUnavailableError("Market prices are not available right now.")
    
    params ={
        "function": "GLOBAL_QUOTE",
        "symbol": ticker,
        "apikey": api_key, 
    }

    try:
        response = requests.get(f"{BASE_URL}/query", params=params, timeout=TIMEOUT)
        response.raise_for_status()
    except requests.Timeout:
        logger.warning("Price request for %s timed out after %s seconds", ticker, TIMEOUT)
        raise PriceUnavailableError(f"The price for {ticker} could not be fetched in time.")
    except requests.RequestException as error:
        # the error's own text can contain the full URL with the key, so we log only its type
        logger.warning("Price request for %s failed: %s", ticker, type(error).__name__)
        raise PriceUnavailableError(f"The price for {ticker} could not be fetched.")

    # 2. the body is not JSON
    try:
        data = response.json()
    except ValueError:
        logger.warning("Price response for %s was not valid JSON", ticker)
        raise PriceUnavailableError(f"The price for {ticker} could not be read.")

    # 3. a 200 with bad news: daily limit reached, unknown ticker, or no quote at all
    quote = data.get("Global Quote") or {}
    price_text = quote.get("05. price")
    if price_text is None:
        if "Note" in data or "Information" in data:
            reason = "request limit reached"
        elif "Error Message" in data:
            reason = "supplier returned an error"
        else:
            reason = "no price in the response"
        logger.warning("No price for %s: %s", ticker, reason)
        raise PriceUnavailableError(f"No price is available for {ticker} right now.")

    # 4. the price text is not a number, or is not a sensible price
    try:
        price = Decimal(price_text)
    except InvalidOperation:
        logger.warning("Price for %s was not a number: %r", ticker, price_text)
        raise PriceUnavailableError(f"The price for {ticker} could not be read.")

    if not price.is_finite() or price <= 0:
        logger.warning("Price for %s was not valid: %s", ticker, price)
        raise PriceUnavailableError(f"The price for {ticker} could not be read.")

    logger.info("Fetched price for %s: %s", ticker, price)
    price_cache[ticker] = (price, time.monotonic())
    return price