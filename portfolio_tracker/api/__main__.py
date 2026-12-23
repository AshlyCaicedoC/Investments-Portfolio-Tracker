import sys
import logging
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from portfolio_tracker import database
from portfolio_tracker.logging_config import configure_logging
from portfolio_tracker.api import create_app

logger = logging.getLogger(__name__)


def database_is_reachable():
    try:
        with database.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        logger.exception("Could not connect to the database at startup")
        return False


def main():
    configure_logging()

    if not database_is_reachable():
        print("The database could not be reached, so the server can't start. "
              "Check that MySQL is running and that your .env settings are right. "
              "Details are in the log file.")
        sys.exit(1)
        
    database.init_db()
    logger.info("Apiserver starting")
    app = create_app()
    # debug stays off: it would show tracebacks to clients
    app.run(debug=False)


if __name__ == "__main__":
    main()