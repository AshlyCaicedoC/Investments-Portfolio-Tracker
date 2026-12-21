import logging

from flask import request
from werkzeug.exceptions import HTTPException

from portfolio_tracker.errors.asset_errors import AssetNotFound, DuplicateAssetError
from portfolio_tracker.errors.base_error import PortfolioTrackerError
from portfolio_tracker.errors.portfolio_errors import DuplicatePortfolioError, PortfolioNotFound
from portfolio_tracker.errors.price_errors import PriceUnavailableError
from portfolio_tracker.api.responses import error_body
from portfolio_tracker.api.schemas import RequestValidationError

logger = logging.getLogger(__name__)

# something the client asked for does not exist
NOT_FOUND = (AssetNotFound, PortfolioNotFound)
# the client tried to create something that already exists
CONFLICT = (DuplicateAssetError, DuplicatePortfolioError)


def status_for(error):
    if isinstance(error, NOT_FOUND):
        return 404
    if isinstance(error, CONFLICT):
        return 409
    if isinstance(error, PriceUnavailableError):
        # not the client's fault: the service we depend on is not available
        return 503
    # every other business error is a broken rule (not enough cash, not enough
    # shares, quantity not above zero, portfolio still holds shares...)
    return 422


def register_error_handlers(app):

    @app.errorhandler(RequestValidationError)
    def handle_invalid_body(error):
        return error_body(str(error), error.problems), 400

    @app.errorhandler(PortfolioTrackerError)
    def handle_business_error(error):
        return error_body(str(error)), status_for(error)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        # unknown URL (404), wrong method (405) and the like: same JSON shape, not HTML
        return error_body(error.description), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        # the full traceback goes to the log; the client only gets a calm message
        logger.exception("Unexpected error on %s %s", request.method, request.path)
        return error_body("Something went wrong on our side. Please try again later."), 500

    @app.after_request
    def log_refusals(response):
        if response.status_code >= 400:
            logger.warning("Refused %s %s with %s",
                           request.method, request.path, response.status_code)
        return response

