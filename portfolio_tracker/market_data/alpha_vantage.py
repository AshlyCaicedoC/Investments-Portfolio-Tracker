import requests
import os 
import logging
from dotenv import load_dotenv
from decimal import Decimal

from portfolio_tracker.errors.price_errors import PriceUnavailableError


logger = logging.getLogger(__name__)

 
load_dotenv() # to get the secrets from .env file 

BASE_URL= "https://www.alphavantage.co"
TIMEOUT= 10 

def fetch_prices(ticker):
    logger.info(f"Received a request to get prices for {ticker}")
    params ={
        "function": "GLOBAL_QUOTE",
        "symbol": ticker,
        "apikey": os.environ["ALPHA_VANTAGE_API_KEY"], 
    }
    try:
        response = requests.get(f"{BASE_URL}/query", params=params, timeout=TIMEOUT)
        response.raise_for_status()
    except requests.RequestException as error:
        logger.error(str(error))     
        raise PriceUnavailableError(str(error))
    data = response.json()
    quote =data.get("Global_Quote", [])
    price = quote.get("05. price")
    return Decimal(price) 