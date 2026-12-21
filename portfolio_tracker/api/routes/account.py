# routes only read the request, call the services and turn the result into a response
from flask import Blueprint

from portfolio_tracker.service.cash_service import deposit_cash, get_cash_balance
from portfolio_tracker.api.responses import as_text
from portfolio_tracker.api.schemas import DepositRequest, read_body

account_bp = Blueprint("account", __name__)


@account_bp.get("/account")
def view_cash_balance():
    return {"balance": as_text(get_cash_balance())}, 200


@account_bp.post("/account/deposits")
def deposit():
    body = read_body(DepositRequest)
    new_balance = deposit_cash(body.amount)
    return {"amount": as_text(body.amount), "balance": as_text(new_balance)}, 201
