# helpers that turn what the services give back into JSON.
# money, quantities and prices always leave as text (never JSON numbers),
# so they are never floats on the client's side, and a missing value leaves as null


def as_text(value):
    if value is None:
        return None
    return str(value)


def error_body(message, details=None):
    # every error response has this same shape, so a client can read all errors
    # with one piece of code. details lists the problems by field (only for a bad body)
    if details is None:
        details = []
    return {"error": message, "details": details}


def asset_json(asset):
    return {"ticker": asset.ticker, "issuer": asset.issuer}


def portfolio_json(portfolio):
    return {"name": portfolio.name, "description": portfolio.description}


def trade_json(portfolio_name, ticker, side, trade):
    # the client didn't choose the price, so we tell them what it was and what it cost
    return {
        "portfolio": portfolio_name,
        "ticker": ticker.upper(),
        "side": side,
        "quantity": as_text(trade.quantity),
        "price": as_text(trade.price_per_share),
        "total": as_text(trade.quantity * trade.price_per_share),
    }
