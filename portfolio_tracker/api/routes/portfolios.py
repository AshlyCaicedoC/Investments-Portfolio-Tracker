# routes only read the request, call the services and turn the result into a response
from flask import Blueprint

from portfolio_tracker.service.portfolio_service import (
    create_portfolio,
    view_all_portfolios,
    delete_portfolio,
    get_portfolio_summary
)
from portfolio_tracker.api.responses import as_text, portfolio_json
from portfolio_tracker.api.schemas import PortfolioRequest, read_body

portfolios_bp = Blueprint("portfolios", __name__)


@portfolios_bp.get("/portfolios")
def print_portfolios():
    portfolios = [portfolio_json(portfolio) for portfolio in view_all_portfolios()]
    return {"portfolios": portfolios}, 200


@portfolios_bp.post("/portfolios")
def create():
    body = read_body(PortfolioRequest)
    portfolio = create_portfolio(body.name, body.description)
    return portfolio_json(portfolio), 201


@portfolios_bp.delete("/portfolios/<name>")
def delete(name):
    delete_portfolio(name)
    return {"message": "Portfolio deleted"}, 200


@portfolios_bp.get("/portfolios/<name>/summary")
def view_summary(name):
    summary = get_portfolio_summary(name)
    portfolio = summary["portfolio"]

    positions = []
    # the assets left out of the totals, because no current price could be fetched
    unpriced_tickers = []

    for row in summary["rows"]:
        if row["current_price"] is None:
            unpriced_tickers.append(row["ticker"])

        positions.append({
            "ticker": row["ticker"],
            "quantity": as_text(row["quantity"]),
            "average_cost": as_text(row["average_cost"]),
            "current_price": as_text(row["current_price"]),
            "market_value": as_text(row["market_value"]),
            "unrealized_gain": as_text(row["unrealized_gain"]),
        })

    return {
        "name": portfolio.name,
        "description": portfolio.description,
        "positions": positions,
        "total_market_value": as_text(summary["total_market_value"]),
        "total_unrealized_gain": as_text(summary["total_unrealized_gain"]),
        "realized_gain": as_text(summary["realized_gain"]),
        "unpriced_tickers": unpriced_tickers,
    }, 200
