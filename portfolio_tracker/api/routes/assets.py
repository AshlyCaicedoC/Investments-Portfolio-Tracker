# routes only read the request, call the services and turn the result into a response
from flask import Blueprint

from portfolio_tracker.service.asset_service import add_asset, list_assets
from portfolio_tracker.api.responses import asset_json
from portfolio_tracker.api.schemas import AssetRequest, read_body

assets_bp = Blueprint("assets", __name__)


@assets_bp.get("/assets")
def print_assets():
    assets = [asset_json(asset) for asset in list_assets()]
    return {"assets": assets}, 200


@assets_bp.post("/assets")
def create_asset():
    body = read_body(AssetRequest)
    asset = add_asset(body.ticker, body.issuer)
    return asset_json(asset), 201
