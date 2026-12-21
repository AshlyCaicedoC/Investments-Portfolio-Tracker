# This file provides a fuction to create a new flask application 

from flask import Flask 

from portfolio_tracker.api.error_handlers import register_error_handlers
from portfolio_tracker.api.routes.account import account_bp
from portfolio_tracker.api.routes.assets import assets_bp
from portfolio_tracker.api.routes.portfolios import portfolios_bp
from portfolio_tracker.api.routes.transactions import transactions_bp

def create_app():
    '''
    return a flask application
    '''
    app = Flask(__name__) #create the application 

    app.register_blueprint(account_bp)
    app.register_blueprint(assets_bp)
    app.register_blueprint(portfolios_bp)
    app.register_blueprint(transactions_bp)

    register_error_handlers(app)

    return app