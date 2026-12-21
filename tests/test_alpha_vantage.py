# these tests check the alpha vantage module without calling the real website.
# we swap requests.get for a fake one that gives back the answer each test picks,
# so the tests run without internet and don't use any of my 25 requests a day
from decimal import Decimal

import pytest
import requests

from portfolio_tracker.market_data import alpha_vantage
from portfolio_tracker.errors.price_errors import PriceUnavailableError

FAKE_KEY = "SECRET123"


class FakeResponse:
    # this acts like the response that requests.get gives back, but only with the parts my code uses
    def __init__(self, status_code=200, body=None, text=None):
        self.status_code = status_code
        self.body = body
        self.text = text

    def raise_for_status(self):
        if self.status_code != 200:
            raise requests.HTTPError(f"{self.status_code} error for url: ...apikey={FAKE_KEY}")

    def json(self):
        # if the body is not JSON, .json() fails, the same way the real one does
        if self.body is None:
            raise ValueError("not JSON")
        return self.body


@pytest.fixture
def supplier(monkeypatch):
    # puts a fake API key in the environment and lets each test decide what alpha vantage answers
    monkeypatch.setenv("ALPHA_VANTAGE_API_KEY", FAKE_KEY)

    def _answer_with(response=None, error=None):
        def fake_get(url, params, timeout):
            if error is not None:
                raise error
            return response

        monkeypatch.setattr(alpha_vantage.requests, "get", fake_get)
    return _answer_with


def quote(price_text):
    # this is how a good answer from alpha vantage looks (only the part my code reads)
    return {"Global Quote": {"01. symbol": "AAPL", "05. price": price_text}}


# success

def test_good_answer_gives_the_price_as_decimal(supplier):
    supplier(FakeResponse(body=quote("195.2700")))
    assert alpha_vantage.fetch_prices("AAPL") == Decimal("195.2700")


def test_request_sends_the_ticker_the_key_and_a_timeout(monkeypatch):
    monkeypatch.setenv("ALPHA_VANTAGE_API_KEY", FAKE_KEY)
    sent = {}

    def fake_get(url, params, timeout):
        sent["params"] = params
        sent["timeout"] = timeout
        return FakeResponse(body=quote("100.0000"))

    monkeypatch.setattr(alpha_vantage.requests, "get", fake_get)
    alpha_vantage.fetch_prices("AAPL")

    assert sent["params"]["symbol"] == "AAPL"
    assert sent["params"]["apikey"] == FAKE_KEY
    assert sent["timeout"] is not None


# every way the request can fail has to end up as a PriceUnavailableError

def test_missing_api_key_gives_no_price(monkeypatch):
    monkeypatch.delenv("ALPHA_VANTAGE_API_KEY", raising=False)
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")


def test_supplier_too_slow_gives_no_price(supplier):
    supplier(error=requests.Timeout())
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")


def test_supplier_down_gives_no_price(supplier):
    supplier(error=requests.ConnectionError())
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")


def test_error_status_gives_no_price(supplier):
    supplier(FakeResponse(status_code=500))
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")


def test_body_that_is_not_json_gives_no_price(supplier):
    supplier(FakeResponse(body=None, text="<html>oops</html>"))
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")


# a 200 with bad news: the status says everything is ok, but there is no price in the body

def test_daily_limit_reached_gives_no_price(supplier):
    supplier(FakeResponse(body={"Information": "our standard API rate limit is 25 requests per day."}))
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")


def test_unknown_ticker_gives_no_price(supplier):
    # this is the real answer alpha vantage gave me when I asked for a ticker that doesn't exist
    supplier(FakeResponse(body={"Global Quote": {}}))
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("ZZZZZZ")


def test_supplier_error_message_gives_no_price(supplier):
    supplier(FakeResponse(body={"Error Message": "the parameter apikey is invalid or missing."}))
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")


def test_price_that_is_not_a_number_gives_no_price(supplier):
    supplier(FakeResponse(body=quote("abc")))
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")


def test_price_of_zero_gives_no_price(supplier):
    supplier(FakeResponse(body=quote("0.0000")))
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")


# logging

def test_failed_price_is_logged_without_the_api_key(supplier, caplog):
    # the error message from a bad status has the url with the key in it, so this checks the key never ends up in the log
    supplier(FakeResponse(status_code=500))
    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")

    assert "AAPL" in caplog.text
    assert FAKE_KEY not in caplog.text

# price cache

@pytest.fixture
def counting_supplier(monkeypatch):
    # like supplier, but it also counts how many times alpha vantage gets called
    monkeypatch.setenv("ALPHA_VANTAGE_API_KEY", FAKE_KEY)
    calls = []
    answers = []

    def fake_get(url, params, timeout):
        calls.append(params["symbol"])
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(alpha_vantage.requests, "get", fake_get)
    return calls, answers


def test_price_fetched_a_moment_ago_is_not_fetched_again(counting_supplier):
    calls, answers = counting_supplier
    answers.append(FakeResponse(body=quote("100.0000")))

    assert alpha_vantage.fetch_prices("AAPL") == Decimal("100.0000")
    assert alpha_vantage.fetch_prices("AAPL") == Decimal("100.0000")
    assert calls == ["AAPL"]


def test_price_is_fetched_again_once_the_cache_time_has_passed(counting_supplier, monkeypatch):
    calls, answers = counting_supplier
    answers.append(FakeResponse(body=quote("100.0000")))
    answers.append(FakeResponse(body=quote("110.0000")))

    # we control the clock, so the test doesn't have to wait 5 minutes
    now = [1000.0]
    monkeypatch.setattr(alpha_vantage.time, "monotonic", lambda: now[0])

    assert alpha_vantage.fetch_prices("AAPL") == Decimal("100.0000")
    now[0] += alpha_vantage.CACHE_SECONDS
    assert alpha_vantage.fetch_prices("AAPL") == Decimal("110.0000")
    assert calls == ["AAPL", "AAPL"]


def test_failed_fetch_is_not_cached(counting_supplier):
    calls, answers = counting_supplier
    answers.append(requests.Timeout())
    answers.append(FakeResponse(body=quote("100.0000")))

    with pytest.raises(PriceUnavailableError):
        alpha_vantage.fetch_prices("AAPL")
    # the next request tries alpha vantage again instead of remembering the failure
    assert alpha_vantage.fetch_prices("AAPL") == Decimal("100.0000")
    assert calls == ["AAPL", "AAPL"]


def test_each_ticker_has_its_own_saved_price(counting_supplier):
    calls, answers = counting_supplier
    answers.append(FakeResponse(body=quote("100.0000")))
    answers.append(FakeResponse(body=quote("400.0000")))

    assert alpha_vantage.fetch_prices("AAPL") == Decimal("100.0000")
    assert alpha_vantage.fetch_prices("MSFT") == Decimal("400.0000")
    assert calls == ["AAPL", "MSFT"]

