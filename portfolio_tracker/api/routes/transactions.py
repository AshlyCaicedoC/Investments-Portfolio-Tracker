# routes only read the request, call the services and turn the result into a response
from flask import Blueprint

from portfolio_tracker.service.cash_service import get_cash_balance
from portfolio_tracker.service.transaction_service import buy, sell
from portfolio_tracker.api.responses import as_text, trade_json
from portfolio_tracker.api.schemas import TradeRequest, read_body

transactions_bp = Blueprint("transactions", __name__)


@transactions_bp.post("/portfolios/<name>/buys")
def create_buy(name):
    body = read_body(TradeRequest)
    trade = buy(name, body.ticker, body.quantity)

    result = trade_json(name, body.ticker, "buy", trade)
    result["balance"] = as_text(get_cash_balance())
    return result, 201


@transactions_bp.post("/portfolios/<name>/sells")
def create_sell(name):
    body = read_body(TradeRequest)
    trade, realized_gain = sell(name, body.ticker, body.quantity)

    result = trade_json(name, body.ticker, "sell", trade)
    result["realized_gain"] = as_text(realized_gain)
    result["balance"] = as_text(get_cash_balance())
    return result, 201
